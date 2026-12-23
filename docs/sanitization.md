# Synthetic data and packaging controls

## Demonstration data

Configuration, events and resource fixtures use synthetic data. Financial labels
are `nome_servidor`, `area_negocio`, `centro_custo` and `equipe`, with example values
such as `demo-vm`, `area-demo`, `cc-demo-001` and `equipe-demo`. Project and resource
names use `demo-*` placeholders. The organization number in the Terraform variables
example is illustrative; it does not identify a configured environment.

The cost-allocation results in README.md describe the complete professional
standardization and automation initiative. They are separate from synthetic test
fixtures and measurements of this implementation.

Platform labels used to identify Terraform and GKE resources remain part of the
technical rules. Customer names, internal systems and operational configurations
are not needed to run the demonstration.

## Indicator and credential checks

The bilingual README is the single location for the professional cost-allocation
indicators. A regression test checks language consistency and prevents their
accidental duplication in other package inputs. Hostname-based attribution in the
results describes a billing dimension, not an additional configured label key.

`scripts/release_guard.py` scans every manifest input, including the complete
README, for selected credential patterns. Financial percentages do not bypass
these checks. Tests inject synthetic credential patterns to verify that findings
are rejected without printing their values.

## Packaging controls

- `release-manifest.txt` lists all source and documentation inputs to the full ZIP.
- `deployment-manifest.txt` lists the function inputs. Terraform and the local ZIP
  helper use this same list, without directory globs.
- The guard rejects unsafe manifest paths, symlinks, sensitive filenames,
  unexpected local files and tracked generated files outside the manifest.
- `.gitignore` excludes local environments, certificates, variable files, state,
  private references, ZIPs and logs. Ignored files can still be force-added;
  `.env.example` and example variable files must contain only synthetic values.
- Git metadata, `.validation/`, `.terraform/`, caches and local environments are
  excluded from the ZIPs. `.terraform.lock.hcl` is an explicit package input,
  distinct from the generated provider directory.

Pattern checks cannot determine whether an arbitrary name or business value is
confidential. Check new examples and archive members for real identifiers and
credentials. Generated directories are excluded from packaging, but are not secure
storage for sensitive data. See [validation](validation.md) for executed checks.
