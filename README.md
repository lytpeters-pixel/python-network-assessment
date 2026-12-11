# Python Network Assessment Tool

Compare an approved service inventory with a locally collected snapshot to identify unapproved listeners, missing expected services and inventory labels that changed. The program operates on two files. Its assessment is deterministic and requires no network access.

## Install and run

Use Python 3.9 or newer. Run directly from the repository root. There are no third-party dependencies.

```sh
python3 -m network_assessment --approved lab/approved.json --observed lab/observed.json
python3 -m network_assessment --approved lab/approved.json --observed lab/observed.json --fail-on-drift
python3 -m unittest discover -s tests -v
```

Each input contains `scope` set to `local-lab` and a `services` array. A row identifies an IP literal, TCP or UDP transport, a numeric port, and a descriptive name. Use approved local lab evidence. Input validation restricts addresses to loopback, RFC 1918 space and IPv6 unique-local space. Address class alone does not establish authorization.

Exit 0 indicates successful evaluation. With `--fail-on-drift`, exit 1 indicates at least one difference. Exit 2 indicates invalid input or a file error.

## Controlled exercise and results

The [approved](lab/approved.json) and [observed](lab/observed.json) snapshots are hand-authored lab data. The [captured output](evidence/comparison.json) records one matched listener, one missing listener, one unexpected listener and one changed label. [Local verification](evidence/verification.md) describes the executed tests.

## Methodology and remediation

`network_assessment/inventory.py` normalizes IP literals and indexes rows by address, protocol and port. A union of the indexes exposes drift in either direction. The comparison treats a name as a label. Confirm the actual service owner before assigning risk.

| Result | Follow-up |
| --- | --- |
| Unexpected | Confirm process ownership, bind scope and business need. Remove the listener or restrict access if unapproved. |
| Missing | Check inventory coverage and whether the service is still required before assuming an outage. |
| Label changed | Confirm owner and protocol against trusted records, then reconcile the expected inventory. |

A snapshot cannot demonstrate reachability from another network segment, service identity, authentication or firewall behavior. Results depend on collection point, freshness and completeness. Wildcard listeners should be resolved to specific interfaces by the evidence owner before comparison.

## Interview preparation

Explain why TCP and UDP on the same port are distinct keys. Describe how IPv6 normalization prevents duplicate entries. Walk through what additional evidence would turn an unexpected service from an inventory discrepancy into a finding.

## Provenance

AI-assisted implementation, documentation and test execution for Peter Olaitan's portfolio. Peter's independent reproduction and review are pending.

## Upgrade verification

Optional exposure and criticality fields add configuration drift and a deterministic triage queue. Unexpected listeners declared on a shared lab segment and missing critical services receive high priority. A higher priority is a review order conditioned on the declarations. It does not verify actual reachability. The [triage fixture output](evidence/triage.md) shows the rule decisions.

```sh
python3 -m network_assessment --approved lab/policy-approved.json --observed lab/policy-observed.json --format markdown
```

```mermaid
flowchart LR
    A[Approved and observed snapshots] --> B[Validate and normalize endpoints] --> C[Compare service and configuration metadata] --> D[JSON or Markdown triage]
```

[Current test transcript](evidence/test-run.txt)
