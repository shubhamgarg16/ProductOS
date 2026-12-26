"""Metrics checked against small cases worked out by hand."""
from datetime import date, timedelta

import pytest

from app import datasets as D
from app.agents.copilot import rule_route
from app.agents.grounding import check, repair
from app.agents.outputs import AnalyticsOutput, Claim
from app.analysis import feedback as F
from app.analysis import metrics as M
from app.analysis import planning as P
from app.analysis.evidence import Evidence

D0 = date(2026, 1, 1)


def ev(user, day, event="use", feature=None):
    return {"user": user, "date": D0 + timedelta(days=day), "event": event, "feature": feature}


def test_active_users_exclude_passive_events_and_need_full_window():
    a = M.activity([ev("a", 0, "signup"), ev("a", 27), ev("b", 21), ev("c", 27, "login")])
    assert (a["dau_latest"], a["wau"], a["mau"], a["mau_prev"]) == (1, 2, 2, None)
    assert M.activity([ev("a", 0), ev("a", 5)])["mau"] is None


def test_activation_leaves_out_users_without_a_full_window():
    joined = {"a": D0, "b": D0, "c": D0 + timedelta(days=8)}
    r = M.activation([ev("a", 7), ev("b", 8), ev("c", 9)], joined, D0 + timedelta(days=10))
    assert (r["users"], r["activated"], r["immature"], r["rate"]) == (2, 1, 1, .5)


def test_retention_uses_only_complete_weeks():
    joined = {"a": D0, "b": D0, "late": D0 + timedelta(days=5)}
    r = M.retention([ev("a", 7), ev("b", 14), ev("late", 12)], joined, D0 + timedelta(days=13), weeks=(1, 2))
    assert (r["points"][0]["users"], r["points"][0]["rate"]) == (2, .5)
    assert r["points"][1]["rate"] is None


def test_revenue_separates_refunds_and_whales():
    rows = [{"user": f"u{i}", "date": D0, "amount": 10.0} for i in range(99)]
    rows += [{"user": "whale", "date": D0, "amount": 1000.0}, {"user": "u1", "date": D0 + timedelta(days=1), "amount": -10.0}]
    r = M.revenue(rows)
    assert (r["net"], r["refunds"], r["median"], r["trimmed_mean"], r["months"][0]["partial"]) == (1980, 10, 10, 10, True)
    assert r["mean"] == pytest.approx(19.9)


def test_significance():
    assert M.z_test(500, 1000, 500, 1000) == 1
    assert M.z_test(600, 1000, 500, 1000) < .001


def test_feedback_counts_customers_and_hides_contact_details():
    rows = [{"user": "a", "text": "It keeps crashing"}] * 6 + [{"user": "b", "text": "App crashed, call +1 415 555 0100 or me@x.com"}]
    f = F.analyse(rows)
    t = f["themes"][0]
    assert (t["key"], t["mentions"], t["customers"]) == ("reliability", 7, 2)
    assert "[email]" in f["items"][-1]["text"] and "[phone]" in f["items"][-1]["text"]


@pytest.mark.parametrize("text,rating,want", [("not good", None, "negative"), ("no errors, great", None, "positive"), ("great", 1, "negative"), ("It is a tool", None, "neutral")])
def test_sentiment(text, rating, want):
    assert F.sentiment(text, rating) == want


def test_rice_and_capacity():
    rows = [{"item": "big", "reach": 100, "impact": 2, "confidence": 80, "effort": 4}, {"item": "small", "reach": 10, "impact": 1, "confidence": .5, "effort": 1}, {"item": "mid", "reach": 50, "impact": 1, "confidence": 1, "effort": 5}]
    r = P.score_roadmap(rows, 5)
    assert [(i["item"], i["rice"], i["fits"]) for i in r["items"]] == [("big", 40, True), ("mid", 10, False), ("small", 5, True)]


def test_dates():
    text = "user_id,date,amount\na,13/02/2026,5\nb,03/02/2026,5\nc,nonsense,5\nd,04/02/2026,abc\n"
    p = D.parse(text, "revenue", {"user": "user_id", "date": "date", "amount": "amount"})
    assert [r["date"].month for r in p.rows] == [2, 2]
    assert sum(p.rejected.values()) == 2
    us = D.parse("user_id,date,amount\na,02/13/2026,5\nb,02/03/2026,5\n", "revenue", {"user": "user_id", "date": "date", "amount": "amount"})
    assert [r["date"].month for r in us.rows] == [2, 2]


def test_repeated_ids_are_dropped_but_identical_rows_are_kept():
    m = {"user": "user_id", "date": "date"}
    assert len(D.parse("event_id,user_id,date\n1,a,2026-01-01\n1,a,2026-01-01\n", "events", m).rows) == 1
    assert len(D.parse("user_id,date\na,2026-01-01\na,2026-01-01\n", "events", m).rows) == 2


@pytest.mark.parametrize("header,kind", [("user_id,event_date,event_name", "events"), ("User ID;Signup Date;Plan", "users"), ("customer,paid_at,amount", None), ("comment,rating", "feedback"),
                                         ("feature,reach,impact,confidence,effort", "roadmap"), ("competitor,feature,support,is_us", "competitors"), ("x,y", None)])
def test_kind_detection(header, kind):
    assert D.detect_kind(header.replace(";", ",").split(",")) == kind


E1 = Evidence(id="a.mau", label="MAU", value=1234, display="1,234", method="m", source="s", origin="uploaded")


def out(text, basis="measured", ids=("a.mau",)):
    return AnalyticsOutput(summary="Fine", findings=[Claim(text=text, basis=basis, evidence_ids=list(ids))], recommendations=[], assumptions=[], data_gaps=[])


def test_grounding_catches_invented_numbers_and_citations():
    assert check(out("MAU is 1,234"), [E1]) == ([], [])
    assert check(out("MAU is 9,999"), [E1])[1]
    assert check(out("MAU is 1,234", ids=["a.nope"]), [E1])[0]
    assert check(out("MAU grew", ids=[]), [E1])[0]
    bad = out("MAU is 1,234", ids=["a.nope"])
    assert repair(bad, [E1]) == 1
    assert (bad.findings[0].basis, bad.findings[0].evidence_ids) == ("assumption", [])


@pytest.mark.parametrize("q,agents", [("What is our retention?", {"analytics"}), ("What do customers complain about?", {"customer"}), ("How do we compare to rivals?", {"competitive"}),
                                      ("Prioritise the roadmap", {"strategy", "analytics", "customer"}), ("Write a PRD for autosave", {"prd", "customer"}),
                                      ("What should we build next?", {"strategy", "analytics", "customer", "competitive"}), ("Tell me a joke", set())])
def test_routing(q, agents):
    assert set(rule_route(q).agents) == agents


def test_reasons_for_not_buying_count_as_negative():
    f = F.analyse([{"text": t, "user": str(i)} for i, t in enumerate(["The total cost was too high", "I experienced a technical issue",
                      "I didn’t find my preferred payment method", "I had concerns about security or trust", "I wasn’t ready to buy yet"])])
    assert {t["key"]: t["negative_customers"] for t in f["themes"]} == {"pricing": 1, "reliability": 1, "billing": 1, "trust": 1}
    assert F.sentiment("No issues, works great") == "positive"
