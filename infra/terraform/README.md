# Terraform deployment example

This is a source-only, parameterized demonstration. Supply sandbox project and
organization values locally; do not use a professional environment for this example.
The default financial keys are `nome_servidor`, `area_negocio`, `centro_custo` and
`equipe`. Only fictional values belong in committed examples.

This example describes Pub/Sub, an aggregated organization Log Sink, a source-built
Cloud Functions Gen2 service, Eventarc delivery, an artifact repository and separate
IAM identities. No `terraform apply` has been run for this project.

## Prerequisites

Use a dedicated sandbox project with billing, Terraform 1.6+ and credentials obtained
outside this repository. The operator needs permissions to enable project services,
manage the named resources and custom roles, grant project/resource IAM, create an
organization-level sink, and act as the build, runtime and trigger service accounts.
Organization logging administration does not imply organization-wide Compute access.
Review required deployment permissions with your administrator rather than granting
Owner to the runtime.

Enable Compute Engine in each selected target project. The example enables required
APIs in the hosting project; it does not change service activation in other projects.
Use project and organization variables and do not commit real `.tfvars`, state or
credentials. Review organization policies for allowed regions, ingress, service
account use and custom build identities.

```powershell
cd infra/terraform
terraform fmt -check -recursive
terraform init -backend=false -input=false
terraform validate
```

These commands validate formatting and provider schemas; they do not create cloud
resources. Provider download requires network access. Once providers are resolved,
commit the generated `.terraform.lock.hcl` after review. No lock file is fabricated
in an offline environment.

To prepare a later sandbox review, copy `terraform.tfvars.example` to a local ignored
`.tfvars` file and replace the synthetic values. A plan requires credentials and is
outside the local validation performed here. Use a protected remote state backend
before an actual deployment; this example intentionally does not choose one.

## IAM boundaries

| Identity | Permission scope |
| --- | --- |
| Sink writer | `roles/pubsub.publisher` on the selected topic only. |
| Trigger service account | `roles/eventarc.eventReceiver` in the host project and `roles/run.invoker` on this function's Cloud Run service. |
| Runtime service account | Project-local custom role in each allowlisted project: instance/disk/snapshot reads, disk/snapshot label updates, zonal/global operation reads. |
| Build service account | Log writer in the host project, Artifact Registry writer on the dedicated repository, conditional Storage object viewer for source/staging objects only. |

The Storage grant is conditional: only objects in the explicit source bucket and
the host project's regional `gcf-v2-sources` / `gcf-v2-uploads` staging buckets match.
It does not permit reading arbitrary project buckets or listing buckets. This follows
Google's documented [build service account conditions](https://docs.cloud.google.com/functions/docs/building).
Verify the exact managed bucket names in a sandbox; a different build path should
receive a reviewed condition change rather than unconditional Storage access.
The runtime identity receives no Storage access.

Custom IAM roles are created independently in each target project because a project
role cannot be granted in another project. The Log Sink also filters to those
projects, reducing events the runtime cannot process. A cross-project disk or
snapshot source must be within the runtime's grants to be read.

Managed Cloud Functions, Cloud Run, Eventarc and Pub/Sub service agents retain their
platform roles. In older projects, authenticated Pub/Sub delivery may additionally
require the Pub/Sub service agent's token-creation grant. This example does not
grant token creation broadly; verify platform service-agent requirements and audit
any extra grant in the sandbox. First deployment can also require service-agent
provisioning to settle before IAM references resolve.

## Packaging and deployment review

The ZIP reads the exact files in `deployment-manifest.txt`. No directory glob is used:
a new Python file under `src/finops_labels/` is not implicitly included. The same
manifest is used by `scripts/package_demo.py --source-only` for an offline ZIP check.
Runtime dependencies are installed from the local package during a source build.

Before any future plan or deployment, run these commands from the demonstration root:

```powershell
python scripts/release_guard.py
python scripts/package_demo.py --source-only
```

The guard checks extra files even when ignored by Git, rejects unsafe manifest paths
and selected secret patterns, and never prints matched values. Review every ZIP member
and the manifests themselves. Do not add files to a manifest merely to bypass a
failed check. Generated directories are excluded from review archives, not certified
as safe places for private data. Packaging checks do not upload the ZIP.

For an authorized deployment, source would be uploaded to a bucket with public
access prevention; images would go to a dedicated repository. No upload or apply
has been performed for this demonstration. See [validation](../../docs/validation.md)
for checks actually executed; HCL formatting does not imply provider-schema approval.

Before deployment, validate provider schemas, check a plan, verify SDK/runtime and
build dependencies, and test all five event shapes in a sandbox. Confirm internal
ingress delivery and invoke IAM. Configure monitoring, retention and handling for
permanent failures. Event retries are enabled, but there is no dead-letter resource
in this example and no automated production rollout.

The function's 540-second timeout accommodates bounded retries for a small number
of disks; very large attachment lists may exceed it. Maximum instance count is
limited to three. Neither the example nor its CI creates resources automatically.
