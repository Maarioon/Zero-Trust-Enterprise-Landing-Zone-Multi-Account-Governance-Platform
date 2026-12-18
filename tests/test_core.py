import pytest

from landing.cidr import Allocator
from landing.scp_lint import lint

GOOD = {"Version": "2012-10-17", "Statement": [
    {"Effect": "Deny", "Action": ["cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "organizations:LeaveOrganization"], "Resource": "*"}]}


def test_good_scp_clean():
    assert lint(GOOD) == []


def test_missing_protection_and_bad_structure():
    d = {"Version": "2012-10-17", "Statement": [{"Effect": "Deny", "Action": "cloudtrail:StopLogging", "Resource": "*"}]}
    assert any("DeleteTrail" in p for p in lint(d))
    assert lint({}) != []


def test_unconditional_deny_all_flagged():
    d = {"Version": "2012-10-17", "Statement": [{"Effect": "Deny", "Action": "*", "Resource": "*"}]}
    assert any("lock the OU out" in p for p in lint(d))


def test_allocator_no_overlap():
    a = Allocator("10.0.0.0/8")
    assert a.allocate("a") == "10.0.0.0/16" and a.allocate("b") == "10.1.0.0/16"
    with pytest.raises(ValueError):
        a.reserve("c", "10.1.5.0/24")
