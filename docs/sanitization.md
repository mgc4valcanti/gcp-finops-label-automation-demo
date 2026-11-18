# Sanitization and release boundaries

## Demonstration scope

This folder is a separate, source-only demonstration. No prior Git directory,
commit metadata, private audit, profile draft, environment or execution log is a
release input. The author has retained the professional cost-allocation indicators
in README.md for review. Those figures describe the complete professional initiative;
they are not fictional fixture data or measurements produced by this code.
No professional figure has been changed or replaced with an invented result.

Financial keys use the demonstration vocabulary `nome_servidor`, `area_negocio`,
`centro_custo` and `equipe`. Example values are `demo-vm`, `area-demo`,
`cc-demo-001` and `equipe-demo`. Project/resource examples use `demo-*` names. The
organization number in the variables template is an illustrative placeholder,
not evidence of access to an organization. No external resource lookup is used to
assert that a syntactically valid identifier is unallocated.

Platform names and labels needed to describe Compute Engine, Terraform and GKE
behavior remain. No customer, employer, backup product or internal system is named.

## Indicators retained exclusively in README.md

The editorial scope permits the existing cost-allocation indicators only in
README.md, in equivalent Portuguese and English descriptions. Other released
documents and code must not duplicate them. A regression test derives the
indicators from the README results section and checks the remaining release inputs.
The word used to describe server-based cost attribution in the results is prose,
not an additional financial label key; configuration retains the four keys above.

The existing release guard does not classify financial percentages as credential
patterns, so no exception or bypass was necessary. README.md is still scanned in
full with exactly the same credential checks as every other authorized input.
Regression tests use the actual README and inject synthetic credential patterns to
verify that its indicators never exempt it, or other files, from those checks.

This is permission to retain the figures in the local review copy, not evidence
of contractual disclosure authorization. Exact professional results can remain
confidential even without customer names or operational identifiers. Obtain the
appropriate authorization before publishing them; technical checks cannot grant it.

## Inclusion controls

- `release-manifest.txt` lists every source/documentation input to a review release.
- `deployment-manifest.txt` lists the exact function inputs. Terraform and the local
  source ZIP helper read this same list, rather than including arbitrary Python files.
- `scripts/release_guard.py` checks manifest paths, symlinks, filename exclusions,
  unexpected local files and selected secret patterns. Findings omit matched values.
- If Git is initialized later, tracked generated files outside the manifest fail
  the guard too. No inherited commit identities are needed for this folder.
- `.gitignore` covers local environments, certificates, JSON variable files, state,
  private references, ZIPs and logs. Ignoring does not prevent forced staging or
  make content safe. `.env.example` and example variable files must stay fictional.
- `.validation/` and other generated directories are not traversed by source review
  and are never included in review ZIPs. Do not force-add or publish them.

The guard cannot determine whether an arbitrary name or business result is
confidential. It does not replace manual review, rights confirmation, dependency
review or a final check of every archive member. A compromised manifest or modified
source can still be unsafe; both require human review.

## Pending publication decisions

1. Review the source, documentation and release ZIP for confidentiality and rights.
2. Confirm any rights needed for the independently implemented demonstration.
3. Confirm specific disclosure authorization for the professional indicators already
   retained in README.md before publication. Their presence here does not assert
   authorization; remove them from the proposed public release if it is not obtained.
4. Choose a distribution license only after the rights review.
5. If a new repository is authorized later, initialize it from these reviewed files,
   with a deliberate public author identity and no inherited refs or history.
6. Create no remote and change no visibility until explicitly instructed.

No public-release authorization is implied by passing tests or source checks.
