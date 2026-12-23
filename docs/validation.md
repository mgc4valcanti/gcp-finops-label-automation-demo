# Validation

## Automated checks

Local execution on 2026-12-23 produced the following results:

| Check | Result |
| --- | --- |
| pytest | **100 passed, none skipped**, including 16 mocked Compute SDK adapter tests and 11 indicator-scope/credential regressions. |
| Application coverage | **98%**: 245 statements, 5 missed. Coverage measures `finops_labels`, not packaging scripts or business results. |
| Ruff lint and formatting | Passed; 26 Python files formatted correctly. |
| Release guard | Passed for all 46 manifest inputs, including README.md. |
| Terraform validation | `Success! The configuration is valid.` |
| Terraform formatting | `terraform -chdir=infra/terraform fmt -check -recursive` passed. |
| Packaging | 46 files in the full ZIP and 10 in the function-source ZIP; member names and bytes matched the manifests and source files. |

Tests cover all five event methods, Terraform-only VM creation, GKE exclusions,
preservation of unrelated labels, duplicate events, fingerprint recovery, transient
API errors, permission failures and malformed messages. SDK calls are mocked; no
Google Cloud credentials are needed.

Additional checks verify the four synthetic label keys across configuration,
Terraform and event fixtures; bilingual indicator consistency; complementary cost
shares; and the percentage-point change. Imports resolve to this repository's
`src/` directory. Credential tests scan the actual README and reject injected
synthetic secrets without echoing their values.

The professional results remain separate from implementation test results. The
relative reduction is an approximate reported indicator; recalculating it from the
displayed cost shares differs in the last decimal place. Underlying billing inputs
are not included in this repository.

## Environment

The local checks used Python 3.14.7, pytest 9.2.0, pytest-cov 7.1.0, Ruff 0.17.5,
Compute SDK 1.58.0, Functions Framework 3.10.2 and Terraform 1.16.2.
CI is configured for Python 3.11 and 3.13; those interpreters were not run locally.

Create an isolated environment and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
python scripts/release_guard.py
python -m pytest --cov=finops_labels --cov-report=term-missing
python -m ruff check .
python -m ruff format --check .
python examples/replay.py
python scripts/package_demo.py --source-only
python scripts/package_demo.py
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform init -backend=false -input=false
terraform -chdir=infra/terraform validate
```

## Validation history

- **2026-11-18:** Terraform initialization with `-backend=false -input=false`,
  schema validation and recursive formatting checks succeeded in Windows
  PowerShell. Providers `hashicorp/archive` v2.8.1 and `hashicorp/google` v7.46.2
  were installed; versions match the dependency lock file.
- **2026-12-23:** pytest, Ruff, release guard, Terraform schema validation and
  formatting checks passed. Terraform initialization was not repeated.
- A previous local Markdown rendering produced ten tables and four Mermaid code
  blocks. The four diagrams passed an isolated Mermaid grammar check with a
  stubbed browser sanitizer; SVG rendering and visual layout were not inspected.
  The diagrams remain unchanged. Current language anchors, local links and fenced
  blocks pass structural checks. The previous HTML renderer depends on an
  unavailable local component, so HTML rendering has not been repeated.
- Synthetic replay processed all five events, propagated the four financial keys
  and preserved unrelated labels.

## Security and operational scope

ZIPs exclude Git metadata, `.terraform/`, `.venv/`, `.validation/`, caches, logs,
coverage output and internal reports. The dependency lock file is included.
The guard checks files outside the manifests even when Git ignores them.

Credential and contextual pattern scans found no customer or employer names,
corporate email addresses, private paths, private IPs, billing-account patterns or
non-demo literal project paths in the examined inputs. Examples retain documented
synthetic resources and an illustrative organization placeholder. A scan of the
single accessible local commit found no credential or contextual pattern matches;
inaccessible remote refs were not examined.

These checks do not include a current dependency-vulnerability assessment or live
GCP integration. Terraform schema validation does not verify effective IAM grants,
event delivery or production behavior. No cloud resources were provisioned.
See [synthetic data and packaging controls](sanitization.md) and the
[Terraform guide](../infra/terraform/README.md) for configuration boundaries.
