# Zero-Trust Enterprise Landing Zone & Multi-Account Governance Platform

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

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

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/Zero-Trust-Enterprise-Landing-Zone-Multi-Account-Governance-Platform.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers the linter and allocator.
- `terraform validate`.
- In a sandbox org: attach the SCP to a test OU and confirm denied actions fail.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/identity-center.md` | Documentation |
| `landing/cidr.py` | Non-overlapping CIDR allocation for spoke VPCs. |
| `landing/scp_lint.py` | Lint Service Control Policy documents before they are attached. |
| `requirements-dev.txt` | Python dependencies |
| `terraform/main.tf` | Terraform configuration (8 resources) |
| `terraform/versions.tf` | Terraform and provider version pins |
| `tests/test_core.py` | Unit tests (4 test functions) |

## License

MIT
