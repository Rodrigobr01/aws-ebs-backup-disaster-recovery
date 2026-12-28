# AWS EBS Backup & Disaster Recovery | v1.2.0

Projeto acadêmico de Rodrigo Pereira Brizola. | [English](docs/README.en.md)

Infraestrutura AWS modular e procedimento reproduzível de backup, restauração e verificação de integridade com Amazon EC2, EBS, Terraform, Bash, IAM e CloudWatch. O ponto de partida é o laboratório concluído em 25/12/2026: **um arquivo excluído foi recuperado de um snapshot EBS**. A solução nova não foi implantada na AWS.

![Architecture](docs/architecture.png)

## Comece sem conta AWS e sem custos de nuvem

Windows 10/11: instale [Git for Windows](https://git-scm.com/download/win) e Python 3.10+ (ou WSL Ubuntu). Abra Git Bash na pasta extraída:

```bash
python -m unittest discover -s tests -v
for f in scripts/*.sh; do bash -n "$f" || exit; done
bash scripts/backup.sh vol-0123456789abcdef0
bash scripts/restore.sh snap-0123456789abcdef0 us-west-2a
python scripts/costs.py --hours 2 --volume-hours 2
```

Os IDs são sintéticos. Os scripts em modo padrão não chamam AWS. Para IaC, instale [Terraform](https://developer.hashicorp.com/terraform/install), acesse a internet para baixar o provider e rode:

```bash
cd infra
terraform init -backend=false
terraform validate
terraform test
```

Os testes Terraform usam provider simulado, sem credenciais AWS. O script PowerShell `scripts/test-local.ps1` também executa as verificações, desde que Bash, Python e Terraform estejam disponíveis no PATH. Git Bash ou WSL é preferível. Não execute `terraform apply` para estudar.

## v1.1.0 — recuperação mensurável

- Registro de marcos UTC de restauração, disponibilidade, associação e verificação.
- RTO observado, idade do ponto de recuperação (RPO), duração técnica e comparação com objetivos configuráveis.
- Relatórios JSON/CSV e seis cenários offline: sucesso, corrupção, arquivo ausente, violação RTO/RPO e falha de restauração.
- Modo real opcional com guardas de custo e verificação do volume montado somente leitura. Os exemplos são simulados, **não são medições AWS reais**.

```bash
python scripts/recovery_drill.py demo --scenario success --output reports/success
```

[Guia detalhado das métricas, exemplos, limites e execução real opcional](docs/recovery-metrics.md).

## v1.2.0 — recuperação local medida
```bash
python scripts/local_recovery.py --scenario all
```
O ensaio cria arquivos temporários próprios, copia backup e restaura bytes, medindo RTO e idade do ponto de recuperação com relógio monotônico. Nenhum comando AWS é chamado. Cinco cenários controlados: sucesso, corrupção, arquivo ausente, falha do backup e falha de restauração. Histórico em JSON e dashboard HTML gerado em `reports/local-dashboard.html`; alertas locais aparecem para integridade, falha ou objetivos violados. O job semanal em GitHub Actions repete o ensaio local (sem deploy ou infraestrutura paga). Não confundir tempos de cópia local com EBS real.

## Conteúdo

- `infra/`: módulos network, compute, storage, monitoring, variáveis e testes IaC.
- `scripts/`: preparação de volume vazio, snapshots, restauração, verificação SHA-256 e estimativa.
- `tests/`: testes offline com CLI AWS falsa.
- `docs/`: [runbook PT-BR](docs/runbook.pt.md), [runbook EN](docs/runbook.en.md), [custos](docs/costs.md), [segurança](docs/security.md), [evidências](docs/lab-evidence.md), [publicação](docs/linkedin.md).
- `.github/workflows/ci.yml`: CI sem apply, sem segredos nem permissões de escrita.

## Segurança e implantação

Por padrão `deploy=false`. Para implantar, exige-se autorização prévia de custos e confirmação explícita no Terraform e nos scripts. A arquitetura moderniza o laboratório: AL2023, gp3, ext4, criptografia, IMDSv2, SSM sem SSH de entrada. O original usou AL2, gp2 e ext3. A instância usa IPv4 público somente para saída HTTPS (pode gerar cobrança). Sem NAT gateway, Fast Snapshot Restore, alarmes com notificações ou endpoints privados pagos. Não é uma solução de DR multi-região ou produção.

## Repositório publicado

```bash
git clone https://github.com/Rodrigobr01/aws-ebs-backup-disaster-recovery.git
cd aws-ebs-backup-disaster-recovery
```

Versão acadêmica v1.2.0. Não publique credenciais, tfstate ou dados de conta. Licença MIT.
