# Validation record

This record covers local checks of this separate demonstration and the successful
Terraform validation confirmed by the owner on 2026-11-18 in a normal Windows
PowerShell terminal. Tooling for the Python checks is reused read-only from an
existing local environment; its installed application package is not used. A
regression test asserts that `finops_labels` imports from this demonstration's
`src/` directory. No environment or Git history is a release input.

## Executed results

| Check | Actual result |
| --- | --- |
| pytest | **100 passed, no skipped tests**, including all 16 mocked Compute SDK adapter tests and 11 added indicator-scope/credential regressions. |
| Application test coverage | **98%** reported by pytest-cov: 245 statements, 5 missed. Scope is `finops_labels`, not the release scripts or a business metric. |
| Ruff lint and Python formatting | Both reexecuted successfully in the final review; Ruff reported no lint findings and 26 files already formatted. |
| Synthetic replay | All five event methods processed; all four financial keys propagated to the disk and snapshot, preserving unrelated fictional labels. |
| Label contract | Default configuration, environment template, Terraform, resource fixtures and VM creation JSON use the same four keys. |
| Release guard | Passed for the 46 explicitly listed release inputs. Regression tests reject unlisted files, credential patterns, unsafe paths, tracked generated files and additional sensitive formats. |
| README indicators | The current guard accepted them before changes. No exception or README bypass was necessary; all credential patterns still scan the entire README. The added tests verify this behavior. |
| Markdown and navigation | README rendered to HTML using a locally installed Marked engine. Ten tables, four Mermaid code blocks, language anchors, local links and matching bilingual command blocks checked. Preview files remain under excluded `.validation/`. |
| Mermaid syntax | All four definitions accepted by the local Mermaid grammar parser; a malformed control was rejected. The browser-only sanitizer was stubbed for this isolated syntax check. SVG generation and visual browser layout were not inspected; release/runtime code was not changed. |
| Source/review archives | Local ZIPs created from their manifests; no upload. Member lists and contents checked against the current reviewed files. |
| Sanitization scope | Professional indicators are intentionally retained only in README.md. Other inputs must not duplicate them; all inputs, including README.md, remain subject to credential checks and review for real identifiers and named environment references. |
| Original project integrity | Hashes of 44 observed files, including application/docs, the private audit and Git HEAD/config/index, match the pre-copy baseline. Private results remain unchanged there. |
| Terraform formatting | `terraform -chdir=infra/terraform fmt -check -recursive` succeeded, confirmed by the owner on 2026-11-18 in normal Windows PowerShell. |
| Terraform initialization | `terraform -chdir=infra/terraform init -backend=false -input=false` succeeded in that terminal, confirmed by the owner on 2026-11-18. |
| Terraform providers | `hashicorp/archive` v2.8.1 and `hashicorp/google` v7.46.2 installed successfully, confirmed by the owner; versions match the provided dependency lock file. |
| Terraform schema validation | Owner-confirmed successful validation on 2026-11-18; reexecuted successfully by the agent for the README-indicator review, returning `Success! The configuration is valid.` |

The Python suite tests label propagation for all five events, Terraform-only VM
creation, GKE exclusion, preservation of unrelated keys, duplicate events, fingerprint
recovery, temporary API failures, permission failures and malformed messages. Added
tests cover the complete fictional label set and the release inclusion boundary.

## Environment and reproducible checks

Python 3.14.7, pytest 9.2.0, pytest-cov 7.1.0, Ruff 0.17.5, Compute SDK 1.58.0 and
Functions Framework 3.10.2 were available locally. Terraform reported 1.16.2.
CI is configured for Python 3.11 and 3.13; those interpreters were not executed here.

In a normal terminal, create an isolated environment in this folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
python scripts/release_guard.py
python -m pytest --cov=finops_labels --cov-report=term-missing
python -m ruff check .
python examples/replay.py
python scripts/package_demo.py --source-only
python scripts/package_demo.py
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform init -backend=false -input=false
terraform -chdir=infra/terraform validate
```

The owner-confirmed Terraform results supersede the earlier access failures in the
restricted terminal. Successful init remains attributed to that normal PowerShell
execution; validate also succeeded in the agent's later rerun. No replacement
checksums were fabricated or verification disabled.
Formatting and schema validation do not demonstrate a cloud deployment, effective
IAM permissions, event delivery or integration behavior in a GCP environment.

## Final technical and confidentiality review

The 100 tests, Ruff and release guard were rerun for this final review. The two ZIPs
were rebuilt after updating this record and checked member by member against the
manifests and current file contents: 46 files in the review release and 10 in the
function source archive. The subsequent README-indicator review updates the README,
regression tests and sanitization/validation documents. It requires no application,
Terraform or release-guard implementation change.

Git metadata, `.terraform/`, `.venv/`, `.validation/`, caches, local logs, coverage
output and internal audit/integrity reports are outside both archives. The explicit
Terraform dependency lock file is an authorized input; it is not the generated
`.terraform/` directory. Local provider installations do not enter the release.

The author intentionally retained the real professional indicators in README.md.
They are not treated as leaked credentials, nor as authorized for public disclosure.
Configuration, code, fixtures and Terraform still use the four demonstration label
keys. Static review and pattern checks look for customer/employer names, named
environment-specific suppliers, private-reference markers, personal paths, private
IPs and real billing identifiers without excluding the README from that review.
The fixtures contain the documented fictional labels/resources and an illustrative
organization-number placeholder; no external query certifies that it is unallocated.

No unresolved failure remains in the recorded unit-test, lint, packaging or
owner-confirmed Terraform schema checks. This is a technical assessment of the
demonstration inputs, not proof of legal ownership, exhaustive DLP, a current
dependency-vulnerability assessment or production deployment readiness. CI's other
Python versions and real GCP integration were not executed in this review.

The release guard already accepts the indicators because it has no blanket rule
against percentages. No exception was added, and no README line or file is skipped
by credential scanning. New regression cases verify acceptance of the actual README,
continued rejection of credential patterns in it and continued scanning elsewhere.
An additional contract test limits the professional indicators to README.md.

Publication authorization, disclosure rights for the indicators now retained in
README.md and selection of a distribution license remain separate open decisions.

## Publication boundary

No remote was created, no commit or push was made, no Git history was copied, and
no GCP resources were applied. Existing professional result figures were neither
changed nor replaced. Their retention in the local README is an author-requested
review decision; public disclosure and any distribution license require separate
approval. See
[sanitization and release boundaries](sanitization.md).
