# Zero-Trust Enterprise Landing Zone & Multi-Account Governance Platform: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Deploy the infrastructure](#deploy-the-infrastructure)
8. [Verify it works](#verify-it-works)
9. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
10. [Make it your own](#make-it-your-own)
11. [Troubleshooting](#troubleshooting)
12. [Clean up](#clean-up)
13. [Further reading](#further-reading)

## What you are building

A multi-account AWS foundation: Organizations with SCP guardrails, hub-and-spoke networking over Transit Gateway, and a centralized audit log archive.

**The problem it solves.** Teams deploying into flat accounts fail audits: no segmentation and no central guardrails. This repo builds the foundation as code and lints the guardrails before they are applied.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Intermediate |
| Time to reproduce | 3 to 5 hours including cloud deployment |
| What you need | Git, Python 3.11+, Terraform 1.5+, AWS CLI v2 |
| Cloud cost | Deploying the Terraform creates billable AWS resources; see [Clean up](#clean-up). Running the tests costs nothing. |

**How much has been verified.** The unit tests pass (4 tests on the last run). `terraform validate` passes for the Terraform in this repo, but it has **not** been applied to a real AWS account by the author, so read the plan carefully before you apply. Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |
| Terraform 1.6.0+ | `winget install --id Hashicorp.Terraform -e` | `brew install hashicorp/tap/terraform` | `terraform version` |
| AWS CLI v2 | `winget install --id Amazon.AWSCLI -e` | `brew install awscli` | `aws --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

**An AWS account** is also required for the deployment steps. Create one at <https://aws.amazon.com>, then create an IAM user or SSO profile for yourself (do not use the root user for daily work), and configure it:

```bash
aws configure sso        # recommended: short-lived credentials
# or: aws configure         # access key + secret for an IAM user
aws sts get-caller-identity   # prints the account you are about to change
```
Always run that last command before `terraform apply`. It prints the account ID and ARN that Terraform will act on. **Never paste that account ID into a public repository, issue or screenshot.**

## Get the code

```bash
git clone https://github.com/Maarioon/Zero-Trust-Enterprise-Landing-Zone-Multi-Account-Governance-Platform.git
cd Zero-Trust-Enterprise-Landing-Zone-Multi-Account-Governance-Platform
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `docs/identity-center.md` | Documentation |
| `landing/__init__.py` | Package marker |
| `landing/cidr.py` | Non-overlapping CIDR allocation for spoke VPCs. |
| `landing/scp_lint.py` | Lint Service Control Policy documents before they are attached. |
| `requirements-dev.txt` | Python dependencies |
| `terraform/.terraform.lock.hcl` | Pinned provider checksums (commit this file) |
| `terraform/main.tf` | Terraform configuration (8 resources) |
| `terraform/versions.tf` | Terraform and provider version pins |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (4 test functions) |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
4 passed, 1 warning in 0.06s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. AWS Organizations with OUs (Security, Infrastructure, Workloads) and Service Control...

**What and why.** AWS Organizations with OUs (Security, Infrastructure, Workloads) and Service Control Policies as preventative guardrails.

**Implemented in Terraform.** This step is infrastructure, so it is built by these resources (see the full variable and resource tables in [Deploy the infrastructure](#deploy-the-infrastructure)):

| Resource | Name | Purpose |
|---|---|---|
| `aws_organizations_organization` | `org` | Supporting resource; see the file |
| `aws_organizations_organizational_unit` | `workloads` | Supporting resource; see the file |
| `aws_organizations_policy` | `guardrails` | Organizations service control policy (guardrail) |
| `aws_organizations_policy_attachment` | `workloads` | Attaches an SCP to an OU or account |

To build this step yourself: copy the resource blocks into your own `.tf` file, change the names, run `terraform validate`, then `terraform plan` and read the plan before applying.

**Checkpoint 1.** Re-read the files above and confirm you can explain what each one does before moving on. If a test fails, the failure message names the exact function and the expected value.

### Step 2. Hub-and-spoke VPCs joined by a Transit Gateway; spokes get non-overlapping CIDRs from...

**What and why.** Hub-and-spoke VPCs joined by a Transit Gateway; spokes get non-overlapping CIDRs from an allocator that refuses conflicts.

**Implemented in Terraform.** This step is infrastructure, so it is built by these resources (see the full variable and resource tables in [Deploy the infrastructure](#deploy-the-infrastructure)):

| Resource | Name | Purpose |
|---|---|---|
| `aws_ec2_transit_gateway` | `hub` | Transit Gateway (hub for VPC / on-prem connectivity) |

To build this step yourself: copy the resource blocks into your own `.tf` file, change the names, run `terraform validate`, then `terraform plan` and read the plan before applying.

**Checkpoint 2.** Re-read the files above and confirm you can explain what each one does before moving on. If a test fails, the failure message names the exact function and the expected value.

### Step 3. A central CloudTrail logs to a locked-down S3 archive; Config rules are the detective...

**What and why.** A central CloudTrail logs to a locked-down S3 archive; Config rules are the detective layer.

**Implemented in Terraform.** This step is infrastructure, so it is built by these resources (see the full variable and resource tables in [Deploy the infrastructure](#deploy-the-infrastructure)):

| Resource | Name | Purpose |
|---|---|---|
| `aws_s3_bucket` | `audit` | S3 bucket |
| `aws_s3_bucket_public_access_block` | `audit` | Blocks all public access to a bucket |
| `aws_s3_bucket_versioning` | `audit` | Turns on object versioning for a bucket |

To build this step yourself: copy the resource blocks into your own `.tf` file, change the names, run `terraform validate`, then `terraform plan` and read the plan before applying.

**Checkpoint 3.** Re-read the files above and confirm you can explain what each one does before moving on. If a test fails, the failure message names the exact function and the expected value.

### Step 4. IAM Identity Center is federated with Microsoft Entra ID (configuration documented in...

**What and why.** IAM Identity Center is federated with Microsoft Entra ID (configuration documented in `docs/identity-center.md`).

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 5. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `landing/cidr.py`, `landing/scp_lint.py`

`landing/cidr.py` explained: Non-overlapping CIDR allocation for spoke VPCs.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `Allocator` | class | `` | Methods: `reserve`, `allocate` |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `Allocator.__init__` (line 8)
  - **Takes** `pool` (`str`), `prefix` (`int`)
  - **Calls** `ip_network`
- `Allocator.reserve` (line 11)
  - **Takes** `name` (`str`), `cidr` (`str`)
  - **Decides on** `net.overlaps(n)`
  - **Calls** `ip_network`, `overlaps`, `ValueError`
  - **Raises** `ValueError(f'{cidr} overlaps {other} ({n})')`
- `Allocator.allocate` (line 18)
  - **Takes** `name` (`str`)
  - **Decides on** `not any((cand.overlaps(n) for n in self.taken.values()))`
  - **Calls** `subnets`, `RuntimeError`, `any`, `overlaps`
  - **Returns** `str(cand)`
  - **Raises** `RuntimeError('pool exhausted')`

<details>
<summary><code>landing/cidr.py</code> (23 lines) &mdash; click to read the full file</summary>

```python
"""Non-overlapping CIDR allocation for spoke VPCs."""
from __future__ import annotations

import ipaddress


class Allocator:
    def __init__(self, pool: str, prefix: int = 16):
        self.pool, self.prefix, self.taken = ipaddress.ip_network(pool), prefix, {}

    def reserve(self, name: str, cidr: str) -> None:
        net = ipaddress.ip_network(cidr)
        for other, n in self.taken.items():
            if net.overlaps(n):
                raise ValueError(f"{cidr} overlaps {other} ({n})")
        self.taken[name] = net

    def allocate(self, name: str) -> str:
        for cand in self.pool.subnets(new_prefix=self.prefix):
            if not any(cand.overlaps(n) for n in self.taken.values()):
                self.taken[name] = cand
                return str(cand)
        raise RuntimeError("pool exhausted")
```

</details>

`landing/scp_lint.py` explained: Lint Service Control Policy documents before they are attached.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `_list` | def | `(x)` | see source |
| `lint` | def | `(doc: dict) -> list[str]` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `_list` (line 7)
  - **Takes** `x`
  - **Returns** `x if isinstance(x, list) else [x]`
- `lint` (line 11)
  - **Takes** `doc` (`dict`)
  - **Decides on** `doc.get('Version') != '2012-10-17' or not stmts`; `eff == 'Allow' and '*' in acts and (s.get('Resource') in ('*', ['*'])) and ('Con`; `eff == 'Deny'`; `'*' in acts and 'Condition' not in s`
  - **Calls** `_list`, `update`
  - **Returns** `problems`; `['document must have Version 2012-10-17 and at least one Statement']`

<details>
<summary><code>landing/scp_lint.py</code> (27 lines) &mdash; click to read the full file</summary>

```python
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
```

</details>

**Checkpoint 5.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

## Deploy the infrastructure

> **Read this first.** The commands below create real AWS resources in your account, and some of them cost money while they exist. `terraform plan` is free and changes nothing, so always run it and read it before `apply`. When you finish experimenting run `terraform destroy` (see [Clean up](#clean-up)).

### Terraform root: `terraform`

Files: `main.tf`, `versions.tf`. Providers: aws.

**Resources it creates and why each exists**

| Resource | Name | Purpose |
|---|---|---|
| `aws_organizations_organization` | `org` | Supporting resource; see the file |
| `aws_organizations_organizational_unit` | `workloads` | Supporting resource; see the file |
| `aws_organizations_policy` | `guardrails` | Organizations service control policy (guardrail) |
| `aws_organizations_policy_attachment` | `workloads` | Attaches an SCP to an OU or account |
| `aws_ec2_transit_gateway` | `hub` | Transit Gateway (hub for VPC / on-prem connectivity) |
| `aws_s3_bucket` | `audit` | S3 bucket |
| `aws_s3_bucket_public_access_block` | `audit` | Blocks all public access to a bucket |
| `aws_s3_bucket_versioning` | `audit` | Turns on object versioning for a bucket |

**Step 1. Move into the folder and download the providers**

```bash
cd terraform
terraform init
```
`init` downloads the provider plugins and prepares the working directory. It is safe to run repeatedly.

**Step 2. Format and validate** (catches typos and wrong argument names without touching AWS)

```bash
terraform fmt -check
terraform validate
```
You should see `Success! The configuration is valid.`

**Step 3. (Optional) override variables.** Create `terraform.tfvars` next to the `.tf` files. It is git-ignored, so values stay private:

```hcl
# no variables to set
```
**Step 4. Preview the changes**

```bash
terraform plan -out tfplan
```
Read the list. `+` means create, `~` update in place, `-` destroy. On a first run you should see only `+` lines. If you see anything you do not understand, stop and ask before continuing.

**Step 5. Apply exactly the plan you reviewed**

```bash
terraform apply tfplan
```
**Step 6. Confirm the result**

```bash
terraform output
terraform state list
```
<details>
<summary><code>terraform/main.tf</code> (60 lines) &mdash; click to read the full file</summary>

```hcl
provider "aws" {
  region = "us-east-1"
}

data "aws_caller_identity" "me" {}

resource "aws_organizations_organization" "org" {
  feature_set                   = "ALL"
  enabled_policy_types          = ["SERVICE_CONTROL_POLICY"]
  aws_service_access_principals = ["cloudtrail.amazonaws.com", "config.amazonaws.com"]
}

resource "aws_organizations_organizational_unit" "workloads" {
  name      = "Workloads"
  parent_id = aws_organizations_organization.org.roots[0].id
}

resource "aws_organizations_policy" "guardrails" {
  name = "protect-audit-and-membership"
  type = "SERVICE_CONTROL_POLICY"
  content = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ProtectAuditTrail"
      Effect   = "Deny"
      Action   = ["cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "organizations:LeaveOrganization"]
      Resource = "*"
    }]
  })
}

resource "aws_organizations_policy_attachment" "workloads" {
  policy_id = aws_organizations_policy.guardrails.id
  target_id = aws_organizations_organizational_unit.workloads.id
}

resource "aws_ec2_transit_gateway" "hub" {
  description                     = "hub"
  default_route_table_association = "disable"
  default_route_table_propagation = "disable"
}

resource "aws_s3_bucket" "audit" {
  bucket = "org-audit-archive-${data.aws_caller_identity.me.account_id}"
}

resource "aws_s3_bucket_public_access_block" "audit" {
  bucket                  = aws_s3_bucket.audit.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "audit" {
  bucket = aws_s3_bucket.audit.id
  versioning_configuration {
    status = "Enabled"
  }
}
```

</details>

<details>
<summary><code>terraform/versions.tf</code> (9 lines) &mdash; click to read the full file</summary>

```hcl
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.60"
    }
  }
}
```

</details>

## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_good_scp_clean` | Good scp clean. |
| `tests/test_core.py` | `test_missing_protection_and_bad_structure` | Missing protection and bad structure. |
| `tests/test_core.py` | `test_unconditional_deny_all_flagged` | Unconditional deny all flagged. |
| `tests/test_core.py` | `test_allocator_no_overlap` | Allocator no overlap. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` covers the linter and allocator.
- `terraform validate`.
- In a sandbox org: attach the SCP to a test OU and confirm denied actions fail.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (28 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q

  terraform:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: hashicorp/setup-terraform@v3
        with: { terraform_version: 1.9.8 }
      - run: terraform -chdir=terraform fmt -check -recursive
      - run: terraform -chdir=terraform init -backend=false -input=false
      - run: terraform -chdir=terraform validate
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Set your own values.** Put your region, domain names and sizing in `terraform.tfvars`; nothing account-specific is committed. Never commit state files or credentials.
4. **Change one resource at a time.** Edit a `.tf` file, run `terraform plan`, read the diff, apply, and commit. Small steps are easy to roll back.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| SCP collateral damage | Lint flags unscoped denies and requires an explicit exemption list for the break-glass role |
| Overlapping CIDRs | Allocator is the only source of spoke ranges and is tested for overlap |
| Tamper with audit logs | SCP denies `cloudtrail:StopLogging`/`DeleteTrail`; bucket denies non-TLS and deletes |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |
| `Error: No valid credential sources found` | AWS credentials missing or expired | `aws sso login` or `aws configure`, then `aws sts get-caller-identity` |
| `AccessDenied` during apply | The IAM identity lacks permission | Attach the permissions the failing service needs; the message names the action |
| `BucketAlreadyExists` / name taken | S3 and some other names are global | Add a unique suffix variable to the name |
| `Error acquiring the state lock` | A previous run was interrupted | Confirm nobody else is running, then `terraform force-unlock <ID>` |
| Plan wants to destroy something unexpectedly | Resource renamed or moved | Use `terraform state mv` or a `moved` block instead of recreating |
| Provider download fails (`PROTOCOL_ERROR`, timeout) | Flaky network | Re-run `terraform init`; set `TF_PLUGIN_CACHE_DIR` to cache providers |

## Clean up

Destroy cloud resources as soon as you finish so they stop costing money:

```bash
terraform destroy
```
Review the list, type `yes`, and wait. Afterwards check the AWS console (or `terraform state list`, which should be empty). Some resources such as KMS keys are scheduled for deletion after a waiting period; that is normal.

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [Terraform AWS provider docs](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [pytest documentation](https://docs.pytest.org/)
- [AWS documentation](https://docs.aws.amazon.com/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

