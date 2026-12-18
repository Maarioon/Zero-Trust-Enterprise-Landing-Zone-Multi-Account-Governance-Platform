# Zero-Trust Enterprise Landing Zone & Multi-Account Governance Platform

A multi-account AWS foundation: Organizations with SCP guardrails, hub-and-spoke networking over Transit Gateway, and a centralized audit log archive.

![Architecture](docs/architecture.svg)

## Problem

Teams deploying into flat accounts fail audits: no segmentation and no central guardrails. This repo builds the foundation as code and lints the guardrails before they are applied.

## Architecture

- AWS Organizations with OUs (Security, Infrastructure, Workloads) and Service Control Policies as preventative guardrails.
- Hub-and-spoke VPCs joined by a Transit Gateway; spokes get non-overlapping CIDRs from an allocator that refuses conflicts.
- A central CloudTrail logs to a locked-down S3 archive; Config rules are the detective layer.
- IAM Identity Center is federated with Microsoft Entra ID (configuration documented in `docs/identity-center.md`).

| Component | Role |
|---|---|
| `landing/scp_lint.py` | Checks SCP JSON: valid structure, no accidental Allow-all, protects the audit trail and org membership |
| `landing/cidr.py` | Allocates spoke CIDRs from a pool and rejects overlaps |
| `terraform/` | Organization, OU, SCPs, Transit Gateway, audit bucket and trail |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| SCP collateral damage | Lint flags unscoped denies and requires an explicit exemption list for the break-glass role |
| Overlapping CIDRs | Allocator is the only source of spoke ranges and is tested for overlap |
| Tamper with audit logs | SCP denies `cloudtrail:StopLogging`/`DeleteTrail`; bucket denies non-TLS and deletes |

## Getting started

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

## How to prove it works

- `pytest` covers the linter and allocator.
- `terraform validate`.
- In a sandbox org: attach the SCP to a test OU and confirm denied actions fail.

## Layout

```
src dirs   landing
terraform/  infrastructure
other       docs
tests/      unit tests
```

## License

MIT
