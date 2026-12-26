import re

from ..analysis import feedback as fb
from ..analysis.evidence import EvidenceBook
from .analytics import add_usage
from .base import AgentSpec, Context, Gathered
from .customer import add_themes
from .outputs import Claim, EdgeCase, Goal, PRDOutput, Requirement, TrackedEvent

STOP = set("a an and the for to of in on with our we i want write prd please create feature that this it is be can users user let allow build add make new product idea about".split())


def words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text.lower())} - STOP


def gather(ctx: Context) -> Gathered:
    g = Gathered(EvidenceBook("prd", ctx.origin))
    if ctx.rows("events"):
        add_usage(ctx, g.book, g.facts, {}, g.gaps)
    if ctx.rows("feedback"):
        f, src = fb.analyse(ctx.rows("feedback")), ctx.source("feedback")
        add_themes(g.book, f, src)
        want = words(ctx.question)
        scored = sorted(((len(want & words(i["text"])), i) for i in f["items"]), key=lambda x: -x[0])
        asked = {k for k, p in fb._THEME.items() if p.search(ctx.question)}
        g.facts["themes"] = [t for t in f["themes"] if t["key"] in asked]
        quotes, seen = [], set()
        for n, i in scored:
            if n >= 2 and i["text"] not in seen and len(quotes) < 4:
                seen.add(i["text"])
                quotes.append(g.book.add(f"quote_{i['id']}", "Related customer comment", None, f"“{i['text'][:280]}”", "Shares words with the idea", src))
        g.facts["quotes"] = quotes
    else:
        g.gaps.append("No feedback file, so customer demand for this idea is unknown")
    return g


def title_of(idea: str) -> str:
    t = re.sub(r"^\s*(please\s+)?((write|create|draft|generate|make)\s+(me\s+)?)?(an?\s+|the\s+)?(prd|spec|product requirements( document)?)?\s*(for|about|on|to)?\s*:?\s*", "", idea.strip(), flags=re.I)
    t = re.split(r"[.\n?!]", t)[0].strip() or idea.strip()
    return (t[0].upper() + t[1:])[:90]


def compose(ctx: Context, g: Gathered) -> PRDOutput:
    b, name = g.book, title_of(ctx.question)
    slug = "_".join(re.findall(r"[a-z0-9]+", name.lower())[:3]) or "feature"
    themes, quotes = g.facts.get("themes", []), g.facts.get("quotes", [])
    problem = [Claim(text=f"{t['name']}: {t['negative_customers']} customers raised this area negatively.", basis="measured", evidence_ids=[f"prd.theme_{t['key']}"]) for t in themes[:2]]
    if quotes:
        problem.append(Claim(text="Customers describe the problem in the comments cited here.", basis="measured", evidence_ids=quotes[:3]))
    if not problem:
        problem = [Claim(text=f"We believe customers need this: {name}. No evidence in this workspace supports or contradicts it.", basis="assumption", evidence_ids=[])]
    goals = [Goal(metric=f"Share of active users who complete “{name}”", baseline="Not measured: the feature does not exist yet", target="Set after the first two weeks of the pilot",
                  timeframe="4 weeks after release", basis="assumption", evidence_ids=[])]
    if e := b.get("retention_w4"):
        goals.append(Goal(metric="Users active in week 4 after joining", baseline=e.display, target="Higher among invited users than in the comparison group", timeframe="Read 5 weeks after the pilot starts",
                          basis="measured", evidence_ids=[e.id]))
    return PRDOutput(
        title=name, problem=problem, goals=goals,
        summary=f"Draft requirements for: {name}. " + ("Workspace data supports the problem." if quotes or themes else "The problem has no supporting evidence yet, so confirm it before building."),
        users=["Main user: active customers who meet this problem today (confirm the segment)", "Also affected: the support team, which will answer questions about it"],
        guardrails=["Error rate of existing features does not rise", "Support messages per active user do not rise"],
        non_goals=["Changing price or plan limits: a separate decision", "Bulk or automated use: only after single use proves valuable"],
        user_stories=[f"As an active customer, I want this: {name}, so that I can finish my task without a workaround.",
                      "As a customer who hits an error, I want to know what happened and keep my work, so that I can try again."],
        requirements=[
            Requirement(id="R1", priority="P0", requirement=f"An eligible user can start and finish the main flow: {name}", acceptance="A test user completes the flow from the usual starting page without help"),
            Requirement(id="R2", priority="P0", requirement="Save the user's input before processing starts", acceptance="Close the tab during processing, reopen it, and the input is still there"),
            Requirement(id="R3", priority="P0", requirement="Show progress, success and failure clearly, with a retry after failure", acceptance="Force a failure: a plain message and a working retry appear, and nothing is charged twice"),
            Requirement(id="R4", priority="P0", requirement="Only the owner can see or change the result", acceptance="A request from another account is refused"),
            Requirement(id="R5", priority="P0", requirement="A switch turns the feature off without a release", acceptance="Turning it off hides the entry point within 5 minutes, and existing results stay readable"),
            Requirement(id="R6", priority="P1", requirement="The user can edit or undo the result", acceptance="After an edit, undo restores the earlier version"),
            Requirement(id="R7", priority="P1", requirement="Works by keyboard and on a small phone screen", acceptance="The flow can be finished with only a keyboard, and on a 375-pixel-wide screen"),
            Requirement(id="R8", priority="P2", requirement="Remember the user's last settings", acceptance="Settings are filled in on the next visit")],
        edge_cases=[EdgeCase(situation="First use with no earlier data", behaviour="Explain what is needed and offer one clear first step"),
                    EdgeCase(situation="The user submits twice", behaviour="Process once and show the same result"),
                    EdgeCase(situation="The connection drops", behaviour="Keep the input and allow a retry"),
                    EdgeCase(situation="The plan limit is reached", behaviour="Say so before work starts, not after"),
                    EdgeCase(situation="Open on two devices", behaviour="Show the latest saved version and warn before overwriting")],
        technical_notes=["Give each submission a unique key so that a retry cannot create a duplicate", "Record how long each request takes, and set a target after the pilot", "Engineering to confirm data storage, retention and deletion"],
        events=[TrackedEvent(name=f"{slug}_started", fires_when="The user submits valid input", properties=["user_id", "request_id", "platform"]),
                TrackedEvent(name=f"{slug}_completed", fires_when="The result is shown", properties=["user_id", "request_id", "duration_ms"]),
                TrackedEvent(name=f"{slug}_failed", fires_when="Processing ends in an error", properties=["user_id", "request_id", "error_type"])],
        rollout=["Internal team for one week", "10% of eligible users chosen at random, with the rest as the comparison group", "Agree the pass mark before the pilot starts", "Everyone, if the main goal improves and no guardrail worsens"],
        risks=["The problem may be less common than assumed. Check with five customers before design starts"], open_questions=["Who exactly is eligible?", "What does the first version leave out?", "What result would make us stop?"],
        assumptions=["Requirements R2 to R8 are a standard starting set, not specific to this idea. Edit them with engineering"], data_gaps=["Engineering effort has not been estimated"])


SPEC = AgentSpec(
    id="prd", name="PRD Writer", description="Turns a product idea into requirements that engineering can build",
    needs="Your idea. Events and feedback files add evidence.", example="Autosave and one-click retry when a generation fails",
    output=PRDOutput, gather=gather, compose=compose,
    instructions="Write a PRD an engineer can estimate. State the problem without the solution. If evidence for the problem is thin, say so plainly. "
                 "Every requirement is testable and numbered R1, R2 and so on. P0 means the release is pointless without it; keep P0 to half or fewer. "
                 "Cover empty, loading, error, repeated and permission cases that are specific to this idea. For AI features include grounding, fallback and quality evaluation. "
                 "Use baselines only from evidence. Mark every proposed target as an assumption.")
