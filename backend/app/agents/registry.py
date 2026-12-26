from . import analytics, competitive, customer, prd, strategy

AGENTS = {m.SPEC.id: m.SPEC for m in (strategy, analytics, customer, prd, competitive)}
# Analysts gather findings first. Builders then use those findings.
ANALYSTS, BUILDERS = ("analytics", "customer", "competitive"), ("strategy", "prd")
