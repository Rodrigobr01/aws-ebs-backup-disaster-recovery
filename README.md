# AWS EBS Backup & Disaster Recovery | v1.0.0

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

## Conteúdo

- `infra/`: módulos network, compute, storage, monitoring, variáveis e testes IaC.
- `scripts/`: preparação de volume vazio, snapshots, restauração, verificação SHA-256 e estimativa.
- `tests/`: testes offline com CLI AWS falsa.
- `docs/`: [runbook PT-BR](docs/runbook.pt.md), [runbook EN](docs/runbook.en.md), [custos](docs/costs.md), [segurança](docs/security.md), [evidências](docs/lab-evidence.md), [publicação](docs/linkedin.md).
- `.github/workflows/ci.yml`: CI sem apply, sem segredos nem permissões de escrita.

## Segurança e implantação

Por padrão `deploy=false`. Para implantar, exige-se autorização prévia de custos e confirmação explícita no Terraform e nos scripts. A arquitetura moderniza o laboratório: AL2023, gp3, ext4, criptografia, IMDSv2, SSM sem SSH de entrada. O original usou AL2, gp2 e ext3. A instância usa IPv4 público somente para saída HTTPS (pode gerar cobrança). Sem NAT gateway, Fast Snapshot Restore, alarmes com notificações ou endpoints privados pagos. Não é uma solução de DR multi-região ou produção.

## Publicação

O repositório está preparado para GitHub, mas não foi enviado. Após criar o repositório vazio `Rodrigobr01/aws-ebs-backup-disaster-recovery` no GitHub, sem README inicial:

```bash
git init -b main
git add .
git commit -m "Release v1.0.0: academic EBS backup and recovery"
git tag -a v1.0.0 -m "Academic release v1.0.0"
git remote add origin https://github.com/Rodrigobr01/aws-ebs-backup-disaster-recovery.git
git push -u origin main
git push origin v1.0.0
```

Crie uma Release do GitHub a partir da tag e inclua notas de CHANGELOG. Se já existir um repositório, revise antes de enviar; não force push. Não publique arquivos de credenciais, tfstate, IDs reais nem informações da conta. Licença MIT como escolha para portfólio aberto; revise antes da publicação.
