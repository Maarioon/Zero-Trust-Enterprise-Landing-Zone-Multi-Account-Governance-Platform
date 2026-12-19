# Hands-on walkthrough: a multi-account landing zone with guardrails you can test

A **landing zone** is the foundation a company builds before any application: many AWS accounts under one Organization, guardrail policies that no account admin can switch off, central logging, and a network hub. Mistakes here are expensive (a bad guardrail can lock everyone out; overlapping IP ranges make accounts impossible to connect later), so this project turns two of the riskiest steps into **tested code**: an SCP linter and a CIDR allocator. It also provides the Terraform foundation.

Time: about 90 minutes. Python 3.11+ for the local part. For the AWS part you need an account that is (or can safely become) the **management account** of an AWS Organization. Do **not** run the Terraform against a production organization: creating an organization and attaching SCPs changes the whole account structure.

---

## Concepts

| Term | Plain meaning |
|---|---|
| **Organization** | A tree that groups your AWS accounts |
| **OU** (organizational unit) | A folder in that tree; policies attached to it apply to every account inside |
| **SCP** (service control policy) | A guardrail that sets the maximum permissions in an account. It never *grants* anything; it can only take permissions away, even from the account's administrators and root user |
| **Transit Gateway** | A hub router that connects many VPCs so they do not need pairwise peering |

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/Zero-Trust-Enterprise-Landing-Zone-Multi-Account-Governance-Platform.git
cd Zero-Trust-Enterprise-Landing-Zone-Multi-Account-Governance-Platform
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. Lint an SCP before you attach it (`landing/scp_lint.py`)

`lint(doc)` returns a list of problems (empty means clean). It checks:

1. The document has `Version: 2012-10-17` and at least one statement.
2. No statement is an **unconditional `Deny *`**, because that would lock the whole OU out, including the people who must fix it.
3. The three **protected actions** are explicitly denied: `cloudtrail:StopLogging`, `cloudtrail:DeleteTrail`, `organizations:LeaveOrganization`. Without these, a compromised account admin could turn off the audit trail or leave the organization to escape the guardrails.

Real outputs:

```text
good policy (denies all three)        -> []
denies only StopLogging               -> ['missing protection: cloudtrail:DeleteTrail is not denied',
                                          'missing protection: organizations:LeaveOrganization is not denied']
Deny * with no condition              -> ['statement 0: unconditional Deny * would lock the OU out',
                                          'missing protection: ... (all three) ...']
{} (empty document)                   -> ['document must have Version 2012-10-17 and at least one Statement']
```

Put `lint` in CI so no SCP change reaches the Organization without passing it. This is far safer than discovering a mistake after attaching the policy. (Test with a **non-production OU** first, always: a linter catches known mistakes, not every mistake.)

## Step 3. Allocate IP ranges without overlap (`landing/cidr.py`)

Every VPC in the company must have a unique, non-overlapping range or they can never be connected through the Transit Gateway. `Allocator("10.0.0.0/8")` hands out `/16` blocks in order and **refuses overlaps**:

```python
a = Allocator("10.0.0.0/8")
a.allocate("prod"), a.allocate("dev"), a.allocate("sandbox")
# ('10.0.0.0/16', '10.1.0.0/16', '10.2.0.0/16')
a.reserve("legacy", "10.1.5.0/24")
# ValueError: 10.1.5.0/24 overlaps dev (10.1.0.0/16)
```

When the pool has no free block left it raises `RuntimeError: pool exhausted` (seen with a deliberately tiny pool). Keep the allocator's `taken` dictionary in version control (or a DynamoDB table) as your single source of truth for IP planning; `reserve` is how you record ranges that already exist (on-premises networks, acquired companies).

## Step 4. The Terraform foundation (`terraform/main.tf`)

| Resource | Why |
|---|---|
| `aws_organizations_organization` | `feature_set = "ALL"`, SCPs enabled, trusted service access for CloudTrail and Config |
| `aws_organizations_organizational_unit.workloads` | The OU where workload accounts live |
| `aws_organizations_policy.guardrails` + attachment | The SCP `protect-audit-and-membership` denying the three protected actions, attached to the Workloads OU. It matches what the linter requires |
| `aws_ec2_transit_gateway.hub` | Hub network with default route-table association **and** propagation disabled: attachments get no connectivity until you explicitly associate a route table (zero-trust networking: segment first, connect on purpose) |
| `aws_s3_bucket.audit` | Audit archive bucket named with the account ID, public access fully blocked, versioning on |

What it does not do (be aware): it does not create member accounts, the CloudTrail organization trail, bucket encryption or Object Lock on the audit bucket, or route tables. Those are the next steps for a real landing zone (or use AWS Control Tower / Landing Zone Accelerator, which package all of this).

```powershell
aws sso login
aws sts get-caller-identity       # confirm you are in the intended management account
cd terraform
terraform init
terraform validate
terraform plan -out tfplan        # read this plan twice
```

Apply only in a disposable lab organization.

## Step 5. Prove the guardrail works

After attaching the SCP to an OU that contains a test account, sign in to that account as an administrator and try `aws cloudtrail stop-logging --name x`. You should get an explicit-deny error mentioning a **service control policy**. Remember the SCP does not apply to the management account itself, which is why you keep workloads out of it.

## Exercises

1. Add a region-restriction SCP (deny everything outside two regions using `aws:RequestedRegion`) and teach the linter to require a `Condition` on it.
2. Add `s3:PutBucketPublicAccessBlock` to the protected list and update the Terraform to match; the test should fail until both agree.
3. Make `Allocator` load and save `taken` as JSON, and add a CI check that no two entries overlap.
4. Add an organization CloudTrail writing to the audit bucket with KMS encryption.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `AWSOrganizationsNotInUseException` or conflicts on apply | The account already is, or is not, in an organization | Import the existing organization (`terraform import`) instead of creating one |
| `PolicyTypeNotEnabled` | SCP policy type not enabled on the root | Enable `SERVICE_CONTROL_POLICY` (it is in `enabled_policy_types`) |
| Locked out after an SCP change | Over-broad deny | Detach the SCP from the management account side; always test on a sandbox OU |
