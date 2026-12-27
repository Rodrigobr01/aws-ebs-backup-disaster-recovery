# Recovery timing & integrity — v1.1.0

[Português](#português) | [English](#english)

## Português

**Critérios acadêmicos (configuráveis, não SLA):** RTO 300 s e RPO 600 s nos exemplos. Ajuste-os às necessidades do negócio antes do exercício. O laboratório de 25/12/2026 recuperou um arquivo; não registrou os tempos de fase. Esta versão não executou recursos AWS reais.

| Indicador | Cálculo |
|---|---|
| RTO observado | falha até arquivo verificado, incluindo espera inicial |
| Tempo técnico de restauração | início do comando de recuperação até montagem e SHA-256 validado |
| RPO observado (idade do ponto recuperável) | falha menos horário do ponto consistente recuperado |
| Fases | início até volume disponível; disponível até confirmação de associação; associação até validação |
| Integridade | SHA-256 do arquivo restaurado igual ao original |

O instante do ponto consistente deve ser registrado na preparação do snapshot, após quiescência. Verifique o snapshot correto e seu horário/metadados; não use o término do waiter como ponto de recuperação. O RPO calculado é uma estimativa temporal de perda possível, não uma contagem de bytes/transações perdidos. A definição de disponibilidade deste teste é **leitura e hash corretos de file.txt**, não prontidão de toda a aplicação ou hidratação completa do EBS. As primeiras leituras podem apresentar latência de inicialização de blocos.

### 1. Exercício gratuito e reproduzível

Python 3.10+; não precisa AWS CLI nem credenciais. Os tempos são **sintéticos/determinísticos**, mas o hash é calculado sobre bytes reais em arquivos temporários.

```bash
python scripts/recovery_drill.py demo --scenario success --output reports/success
python scripts/recovery_drill.py demo --scenario corruption --output reports/corruption
python scripts/recovery_drill.py demo --scenario missing-file --output reports/missing-file
python scripts/recovery_drill.py demo --scenario rto-breach --output reports/rto-breach
python scripts/recovery_drill.py demo --scenario rpo-breach --output reports/rpo-breach
python scripts/recovery_drill.py demo --scenario restore-failure --output reports/restore-failure
```

Cada cenário gera JSON e CSV; `mode=simulation` identifica os tempos fictícios. `demo` retorna zero quando gera o relatório mesmo em cenário de falha intencional. Os objetivos só são aprovados se houve validação, e o RTO fica nulo em caso de falha/incompletude. O RPO pode ser calculado antes da recuperação, como idade do ponto selecionado. Não sobrescreva resultados: use nova pasta em cada teste.

### 2. Exercício real opcional — não execute sem autorização de custos

Siga [runbook PT](runbook.pt.md) etapas 1–3 para preparar volume, fonte desmontada consistente, snapshot concluído, guardar hash e horário UTC do ponto de recuperação. Use uma instância Linux Nitro de laboratório, uma sessão por vez, sincronização NTP/UTC no operador e na EC2 e mesmos arquivos de código. Use credenciais temporárias do operador com IAM mínimo; não copie credenciais nem publique estado, IDs, hashes ou relatórios reais sem revisão. Mantenha criptografia EBS e os limites de custo existentes. A associação/montagem é deliberadamente manual, para que o operador confira AZ, ID e dispositivo e nunca formate o clone.

Registre a hora real da simulação de falha (UTC, antes de excluir o arquivo acadêmico). Substitua todos os valores em maiúsculas; **não use valores fictícios em modo real**:

```bash
python scripts/recovery_drill.py start reports/drill-state.json \
  --snapshot SNAP_ID --recovery-point POINT_UTC --failure-at FAILURE_UTC \
  --expected-sha256 HASH_ORIGINAL --rto 300 --rpo 600
# Somente depois de autorização explícita, com a região e AZ conferidas:
export AWS_REGION=us-west-2
export ALLOW_AWS_CHARGES=I_ACCEPT_AWS_CHARGES
python scripts/recovery_drill.py restore reports/drill-state.json --zone us-west-2a --execute
```

O comando registra início antes de invocar restore.sh (inclui prechecks) e fim após o waiter volume-available. Em caso de erro, preserve o estado/ID impresso; inspecione a AWS e limpe recursos criados antes de outro teste. Não repita às cegas. Não há novas permissões AWS nem chamadas CloudWatch neste recurso.

Associe **o volume restaurado** à instância de teste na mesma AZ pelo Console. Após confirmar associação, no operador:

```bash
python scripts/recovery_drill.py attached reports/drill-state.json
```

Transfira somente o estado JSON e o script Python para a instância por canal privado autorizado (por exemplo Session Manager conforme política local). A confirmação `attached` é do operador, não um waiter AWS. Na instância, confirme caminho do volume pelo ID estável Nitro, monte em /mnt/data-store2 somente leitura, não formate:

```bash
sudo mkdir -p /mnt/data-store2
sudo mount -o ro,noload CAMINHO_EBS_RESTAURADO /mnt/data-store2
sudo python3 recovery_drill.py verify drill-state.json --mount /mnt/data-store2
sudo python3 recovery_drill.py report drill-state.json --output reports/real-01
```

A verificação exige um ponto de montagem exato, somente leitura, correspondente ao ID EBS do estado e SHA-256 do arquivo. O comando verify retorna 0 somente se todos os critérios forem atendidos, 1 em caso de falha ou objetivos excedidos e 2 para erro de entrada/execução. Mesmo se verify retornar diferente de zero, execute report para registrar o resultado. Se o relógio retroceder ou etapas estiverem fora de ordem, não avance: investigue e reinicie com novo estado. A duração inclui intervenção manual e transferência de estado. Relatórios não incluem IDs de recurso nem hashes; ainda assim revise timestamps e dados antes de compartilhar. O estado JSON deve permanecer privado.

Execute limpeza do [runbook](runbook.pt.md#6-limpeza-obrigatória) após o teste. Volumes/snapshots podem gerar cobrança; avalie [preços do EBS](https://aws.amazon.com/ebs/pricing/) antes de qualquer execução. Para operação real, revise métricas CloudWatch/CloudTrail, privilégios mínimos e logs protegidos; este ensaio não instala serviços de monitoramento adicionais.

### 3. Evidência simulada esperada

| Cenário | RTO observado (s) | RPO observado (s) | Resultado |
|---|---:|---:|---|
| success | 120 | 120 | pass |
| corruption | — | 120 | failed |
| missing-file | — | 120 | failed |
| rto-breach | 400 | 120 | objective_breach |
| rpo-breach | 120 | 1800 | objective_breach |
| restore-failure | — | 120 | failed |

**Todos os números da tabela são simulados.** Não representam benchmarks reais. O CI executa esses cenários e disponibiliza os relatórios como artefatos.

## English

**Lab targets**, not SLAs: 300 s RTO, 600 s RPO in demos. Observed RTO is failure-to-file-validation; technical restore duration is restore invocation-to-read-only mounted file SHA-256 validation, including operator time. RPO is failure minus consistent recovery point, not backup completion or a count of lost records. The original AWS lab recovered a file, but had no consolidated phase timings. No live cloud execution was performed for this release.

Run the six `demo` commands above without credentials. Simulated timestamps are deterministic; SHA-256 is computed on real temporary file bytes. JSON and CSV are explicitly labeled simulation; failures never emit a successful end-to-end RTO. Exit zero means demo/report generation succeeded, not that the deliberately simulated scenario passed.

For a separately authorized real lab, follow [English runbook](runbook.en.md) and the commands above. Record the actual consistent recovery point, failure UTC timestamp and expected SHA-256. Run `start`, then `restore --execute` only with the existing approval guard. Record `attached` immediately after manually confirming the new volume attachment. Securely transfer the state and script to the test Nitro EC2 instance, mount the exact restored disk read-only, run `verify` and `report`. Do not format, publish state, retry failed creation blindly or omit cleanup. Use synchronized clocks; handoffs and manual actions are included. File readiness is not full volume initialization or application readiness. Real volumes and snapshots can incur charges; review [EBS pricing](https://aws.amazon.com/ebs/pricing/).

Official references: [EBS snapshots](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-snapshots.html), [attach a volume](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-attaching-volume.html), [EBS volume performance](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-performance.html).
