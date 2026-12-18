"""Lint Service Control Policy documents before they are attached."""
from __future__ import annotations

PROTECTED = {"cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "organizations:LeaveOrganization"}


def _list(x):
    return x if isinstance(x, list) else [x]


def lint(doc: dict) -> list[str]:
    problems = []
    stmts = doc.get("Statement")
    if doc.get("Version") != "2012-10-17" or not stmts:
        return ["document must have Version 2012-10-17 and at least one Statement"]
    denied = set()
    for i, s in enumerate(_list(stmts)):
        eff, acts = s.get("Effect"), _list(s.get("Action", []))
        if eff == "Allow" and "*" in acts and s.get("Resource") in ("*", ["*"]) and "Condition" not in s:
            pass   # FullAWSAccess-style allow is normal in SCP allow-lists
        if eff == "Deny":
            denied.update(acts)
            if "*" in acts and "Condition" not in s:
                problems.append(f"statement {i}: unconditional Deny * would lock the OU out")
    for p in sorted(PROTECTED - denied):
        problems.append(f"missing protection: {p} is not denied")
    return problems
