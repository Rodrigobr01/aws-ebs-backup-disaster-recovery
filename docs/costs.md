# Estimativa de custos / Cost estimate

Estimativas ilustrativas em USD, taxas editáveis em scripts/costs.py; não são cotação da região Oregon nem confirmação de Free Tier. Premissas de referência: Linux t3.micro USD 0,0104/h (exemplo us-east-1), IPv4 USD 0,005/h, gp3 USD 0,08/GiB-mês, snapshot standard USD 0,05/GiB-mês e 1 alarme USD 0,10/mês, 730 horas/mês. 8 GiB root + 1 GiB data + 1 GiB restored. Snapshot pressupõe 1 GiB faturável por um mês; na prática a cobrança depende dos blocos usados e retenção. Alarme tratado conservadoramente como mês inteiro.

| Item | 2h compute + volumes / snapshot 1 mês | 730h |
|---|---:|---:|
| EC2 | $0.0208 | $7.592 |
| IPv4 | $0.0100 | $3.650 |
| EBS 10 GiB | $0.0022 | $0.800 |
| Snapshot 1 GiB-month | $0.0500 | $0.050 |
| 1 alarm | $0.1000 | $0.100 |
| Total estimado | $0.1830 | $12.192 |

A execução offline não faz chamadas AWS e tem custo AWS zero. GitHub Actions em repositório público pode usar runners padrão conforme cotas/regras vigentes. Custos reais variam: região, retenção, tráfego, impostos, KMS, créditos de CPU, uso de outros serviços. Confira a calculadora antes de qualquer apply. O projeto não usa NAT, FSR ou SNS. Não considere Free Tier garantido.

EN: Illustrative assumptions only, not a regional quote. Cloud-free execution costs USD 0 in AWS; approved cloud usage may incur fees. Calculator accepts usage inputs. Delete the instance, storage, snapshots and alarm after validation.

Referências oficiais / Official references (consultadas em 25/12/2026):
- https://aws.amazon.com/ebs/pricing/
- https://aws.amazon.com/ec2/pricing/on-demand/
- https://aws.amazon.com/ec2/instance-types/t3/
- https://aws.amazon.com/vpc/pricing/
- https://aws.amazon.com/cloudwatch/pricing/
- https://calculator.aws/
- https://docs.aws.amazon.com/ebs/latest/userguide/ebs-creating-snapshot.html
