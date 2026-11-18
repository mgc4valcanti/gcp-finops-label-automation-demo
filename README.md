# FinOps Cost Allocation Automation | Google Cloud

**Automação de alocação de custos com Python, Cloud Audit Logs, Pub/Sub, Cloud Run Functions e Terraform.**

[Português](#portugues) | [English](#english)

---

<a id="portugues"></a>

## Português

### Visão geral

Projeto demonstrativo de automação FinOps no Google Cloud, baseado em uma iniciativa profissional de melhoria da governança e da rastreabilidade de custos de infraestrutura.

A solução utiliza uma arquitetura orientada a eventos para automatizar a propagação de labels financeiras entre máquinas virtuais, discos persistentes e snapshots do Compute Engine.

O objetivo é garantir que recursos associados a uma carga de trabalho mantenham metadados consistentes, permitindo análises de custos mais precisas por servidor, área de negócio, centro de custo e equipe.

### Resultados da iniciativa FinOps

A iniciativa completa de padronização e automação apresentou a seguinte evolução na identificação de custos por hostname:

| Indicador | Antes | Depois |
|---|---:|---:|
| Custos identificados por hostname | 56,9% | **97,1%** |
| Custos sem identificação | 43,1% | **2,9%** |

**Principais resultados:**

- **+40,2 pontos percentuais** na cobertura de custos identificados por hostname.
- **Aproximadamente 93% de redução relativa** na parcela de custos sem identificação.
- Maior rastreabilidade dos custos associados a VMs, discos e snapshots.
- Melhoria na consistência dos metadados utilizados em análises de Cost Allocation.

Esses indicadores representam os resultados observados na iniciativa profissional completa, que incluiu a padronização de recursos existentes e a automação da propagação de labels.

Os percentuais não representam economia financeira direta nem resultados obtidos pela execução deste código demonstrativo.

### O problema

No Google Cloud, uma máquina virtual pode gerar custos em diferentes recursos, como:

- Instância do Compute Engine.
- Discos persistentes associados.
- Snapshots utilizados em rotinas de backup e recuperação.

Embora esses recursos estejam relacionados operacionalmente, seus custos não são necessariamente consolidados automaticamente por servidor nos relatórios de faturamento.

Quando as labels financeiras existem apenas na VM, parte dos gastos associados aos discos e snapshots pode permanecer sem identificação adequada nas análises de custos.

Isso dificulta a visibilidade financeira, a distribuição dos gastos entre áreas e a identificação de oportunidades de otimização.

### A solução

A iniciativa FinOps combinou duas frentes complementares:

**1. Padronização dos recursos existentes**

Revisão e correção dos metadados financeiros de VMs, discos e snapshots para melhorar a identificação de custos já existentes.

**2. Automação da propagação de labels**

Implementação de um fluxo orientado a eventos para manter os metadados consistentes em novos recursos e em operações de associação entre VMs e discos.

Este repositório apresenta uma implementação demonstrativa independente da segunda frente, utilizando eventos e recursos fictícios.

As labels utilizadas na demonstração são:

| Label | Finalidade |
|---|---|
| `nome_servidor` | Identificar o servidor associado ao recurso |
| `area_negocio` | Classificar a área responsável |
| `centro_custo` | Apoiar a alocação financeira |
| `equipe` | Identificar a equipe responsável |

A automação consulta os metadados atuais dos recursos e propaga somente as chaves configuradas.

Labels não relacionadas são preservadas. Eventos duplicados não geram novas alterações quando o recurso já possui os valores esperados.

### Arquitetura

A solução utiliza serviços gerenciados do Google Cloud para identificar eventos de criação e associação de recursos e executar a propagação automática de labels.

```mermaid
flowchart TD
    A["Cloud Audit Logs"] --> B["Log Sink organizacional"]
    B --> C["Pub/Sub"]
    C --> D["Cloud Run Functions Gen2"]
    D --> E["Compute Engine API"]
    E --> F["Consulta e atualização de labels"]
```

**Fluxo de propagação:**

```mermaid
flowchart LR
    VM["Compute Engine VM"] -->|Labels financeiras| DISK["Persistent Disk"]
    DISK -->|Labels financeiras| SNAP["Snapshot"]
```

A função consulta as labels existentes na origem e atualiza apenas os discos e snapshots elegíveis. As labels das VMs não são modificadas pela automação.

Para mais detalhes, consulte a [documentação da arquitetura](docs/architecture.md).

### Eventos monitorados

A implementação demonstrativa contempla cinco métodos do Compute Engine registrados nos Audit Logs:

| Evento | Comportamento |
|---|---|
| `v1.compute.disks.insert` | Propagação de labels da VM de origem para um novo disco |
| `v1.compute.instances.attachDisk` | Propagação de labels da VM para um disco anexado |
| `v1.compute.instances.insert` | Propagação para discos persistentes de VMs elegíveis provisionadas via Terraform |
| `v1.compute.snapshots.insert` | Propagação de labels do disco de origem para o snapshot |
| `v1.compute.disks.createSnapshot` | Propagação de labels durante a criação de snapshots |

A solução também contempla:

- Exclusão de recursos associados ao GKE conforme as regras de identificação configuradas.
- Preservação de labels não relacionadas às chaves financeiras.
- Idempotência no processamento de eventos duplicados.
- Retentativas limitadas para falhas temporárias da API.
- Tratamento de conflitos de fingerprint com nova leitura dos recursos.
- Validação dos eventos e dos recursos de origem e destino.

As regras e limitações estão documentadas em [decisões técnicas](docs/design-decisions.md).

### Tecnologias utilizadas

| Categoria | Tecnologias |
|---|---|
| Cloud | Google Cloud Platform |
| Computação | Compute Engine |
| Eventos | Cloud Audit Logs, Log Sink e Pub/Sub |
| Serverless | Cloud Run Functions / Cloud Functions Gen2 |
| Desenvolvimento | Python e Compute Engine SDK |
| Infraestrutura como código | Terraform |
| Qualidade | pytest, Ruff e GitHub Actions |

### Validação técnica

A implementação demonstrativa foi submetida a testes automatizados e verificações de qualidade.

| Verificação | Resultado |
|---|---|
| Testes automatizados | **100 aprovados** |
| Cobertura do pacote Python | **98%** |
| Ruff | Aprovado |
| Terraform init | Concluído |
| Terraform validate | Configuração válida |
| Terraform fmt | Aprovado |
| Verificação de arquivos de entrega | Aprovada |
| Varredura de padrões sensíveis | Nenhuma ocorrência identificada nos arquivos de entrega |

Os testes utilizam recursos sintéticos e clientes simulados, sem necessidade de executar operações em projetos reais do Google Cloud.

Essas validações não representam a comprovação de um deployment em produção.

Consulte o [registro de validação](docs/validation.md) para detalhes.

### Execução local

**Pré-requisitos:** Python 3.11 ou superior.

Clone o repositório e crie um ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Execute as verificações e os testes:

```powershell
python scripts/release_guard.py

python -m pytest --cov=finops_labels --cov-report=term-missing

python -m ruff check .

python examples/replay.py
```

O replay demonstra o processamento dos cinco eventos utilizando os recursos fictícios disponíveis em `examples/resources.json` e `examples/sample_events/`.

Não são necessárias credenciais Google Cloud para executar os testes ou o replay.

### Terraform e empacotamento

O repositório contém um exemplo parametrizado de infraestrutura para demonstrar os componentes necessários à automação.

A entrega utiliza manifestos explícitos para controlar os arquivos incluídos nos pacotes e reduzir o risco de empacotamento de dados ou configurações locais.

Para executar a validação do Terraform:

```powershell
terraform -chdir=infra/terraform init -backend=false -input=false

terraform -chdir=infra/terraform validate

terraform -chdir=infra/terraform fmt -check -recursive
```

Esses comandos não provisionam recursos.

Consulte o [guia Terraform](infra/terraform/README.md) para detalhes da configuração demonstrativa.

### Escopo e limitações

Esta implementação demonstra a propagação de labels em discos persistentes zonais e snapshots globais.

Ela não realiza correção retroativa de recursos históricos, reconciliação periódica ou análise direta dos dados de faturamento.

Como os eventos são processados de forma independente, pode haver situações em que seja necessária uma reconciliação posterior. Discos compartilhados e operações de backup também exigem regras específicas de responsabilidade.

O projeto utiliza nomes, identificadores e eventos fictícios, sem configurações operacionais do ambiente profissional original.

A execução em um ambiente Google Cloud exige avaliação adicional de IAM, monitoramento, tratamento de falhas e políticas de segurança.

### Direitos e divulgação

Os resultados reais foram mantidos neste README para revisão, por decisão do autor.
Sua presença e a aprovação dos checks técnicos não comprovam autorização contratual
para divulgação. A publicação da demonstração e dos indicadores depende de revisão
dos direitos aplicáveis e aprovação explícita. Nenhuma licença de distribuição foi
escolhida.

---

<a id="english"></a>

## English

### Overview

A Google Cloud FinOps automation demonstration based on a professional initiative focused on improving cloud cost governance and infrastructure cost visibility.

The solution uses an event-driven architecture to automate financial label propagation across Compute Engine virtual machines, persistent disks, and snapshots.

Its goal is to maintain consistent financial metadata across related resources, enabling more accurate cost allocation by server, business area, cost center, and team.

### FinOps initiative results

The complete standardization and automation initiative delivered the following improvement in hostname-based cost attribution:

| Metric | Before | After |
|---|---:|---:|
| Costs attributed by hostname | 56.9% | **97.1%** |
| Unattributed costs | 43.1% | **2.9%** |

**Key outcomes:**

- **+40.2 percentage points** in hostname-based cost attribution coverage.
- **Approximately 93% relative reduction** in unattributed costs.
- Improved cost traceability across VMs, persistent disks, and snapshots.
- More consistent financial metadata for cost allocation analysis.

These figures represent the complete professional initiative, including existing-resource standardization and automated label propagation.

They do not represent direct financial savings or benchmark results produced by this demonstration.

### The challenge

A Compute Engine workload can generate charges across multiple resources, including virtual machines, persistent disks, and snapshots.

Although these resources are operationally related, Google Cloud billing does not universally consolidate their costs under a single VM.

When financial labels exist only on the VM, associated storage costs may remain unattributed in billing analysis.

This reduces financial visibility and makes it harder to allocate cloud spending across organizational units.

### The solution

The professional initiative combined two complementary approaches:

**1. Standardizing existing resources**

Reviewing and correcting financial metadata across existing VMs, disks, and snapshots.

**2. Automating label propagation**

Implementing event-driven workflows to maintain consistent metadata as resources are created or attached.

This repository provides an independent demonstration of the automation component, using synthetic resources and events.

The demonstration uses four configurable financial labels:

| Label | Purpose |
|---|---|
| `nome_servidor` | Server identification |
| `area_negocio` | Responsible business area |
| `centro_custo` | Financial cost center |
| `equipe` | Responsible team |

Only configured label keys are propagated. Unrelated labels are preserved, and duplicate events do not trigger unnecessary updates.

### Architecture

```mermaid
flowchart TD
    A["Cloud Audit Logs"] --> B["Organization-level Log Sink"]
    B --> C["Pub/Sub"]
    C --> D["Cloud Run Functions Gen2"]
    D --> E["Compute Engine API"]
    E --> F["Read and update labels"]
```

**Propagation flow:**

```mermaid
flowchart LR
    VM["Compute Engine VM"] -->|Financial labels| DISK["Persistent Disk"]
    DISK -->|Financial labels| SNAP["Snapshot"]
```

The function reads current source metadata and updates eligible disk and snapshot labels without modifying VM labels.

See the [architecture documentation](docs/architecture.md).

### Supported events

| Compute Engine Audit Log method | Behavior |
|---|---|
| `v1.compute.disks.insert` | Propagates labels from the source VM to a new disk |
| `v1.compute.instances.attachDisk` | Propagates VM labels to attached disks |
| `v1.compute.instances.insert` | Propagates labels to eligible Terraform-provisioned VM disks |
| `v1.compute.snapshots.insert` | Propagates labels from the source disk to a snapshot |
| `v1.compute.disks.createSnapshot` | Propagates labels during snapshot creation |

The demonstration also includes GKE resource exclusions, idempotent processing, preservation of unrelated labels, bounded retries, fingerprint conflict handling, and source and target validation.

See [design decisions](docs/design-decisions.md) for additional details.

### Technology stack

| Category | Technologies |
|---|---|
| Cloud | Google Cloud Platform |
| Compute | Compute Engine |
| Events | Cloud Audit Logs, Log Sink, Pub/Sub |
| Serverless | Cloud Run Functions / Cloud Functions Gen2 |
| Development | Python, Compute Engine SDK |
| Infrastructure as Code | Terraform |
| Quality | pytest, Ruff, GitHub Actions |

### Technical validation

| Check | Result |
|---|---|
| Automated tests | **100 passed** |
| Python package coverage | **98%** |
| Ruff | Passed |
| Terraform init | Successful |
| Terraform validate | Valid configuration |
| Terraform fmt | Passed |
| Release manifest checks | Passed |
| Sensitive-pattern scan | No findings in release inputs |

Tests use synthetic resources and mocked clients. No live Google Cloud environment is required.

These checks do not establish successful production deployment.

See the [validation record](docs/validation.md).

### Run locally

**Requirement:** Python 3.11 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Run the checks and synthetic event replay:

```powershell
python scripts/release_guard.py

python -m pytest --cov=finops_labels --cov-report=term-missing

python -m ruff check .

python examples/replay.py
```

The replay processes five synthetic Audit Log events using the fictional resources in `examples/resources.json` and `examples/sample_events/`.

No Google Cloud credentials are required for local tests.

### Terraform and packaging

The repository includes a parameterized Terraform infrastructure example.

Explicit deployment and release manifests control which files are included in generated packages.

```powershell
terraform -chdir=infra/terraform init -backend=false -input=false

terraform -chdir=infra/terraform validate

terraform -chdir=infra/terraform fmt -check -recursive
```

These commands do not provision cloud resources.

See the [Terraform guide](infra/terraform/README.md).

### Scope and limitations

The demonstration supports zonal persistent disks and global snapshots.

It does not perform historical backfill, periodic reconciliation, or direct billing data analysis.

Independent events may arrive out of order, and shared or backup disks require explicit ownership policies.

All resource names, identifiers, and events are fictional. The demonstration does not contain operational configurations from the original professional environment.

Production deployment requires additional IAM, monitoring, failure-handling, and security review.

### Rights and disclosure

The author retained the real results in this README for review. Their presence and
passing technical checks do not establish contractual authorization to disclose
them. Publishing the demonstration and its indicators requires a review of the
applicable rights and explicit approval. No distribution license has been selected.
