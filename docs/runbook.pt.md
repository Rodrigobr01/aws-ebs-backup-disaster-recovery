# Runbook — recuperação (PT-BR)

## 0. Limites e pré-requisitos
O percurso offline é gratuito. As etapas reais abaixo são opcionais, **somente após autorização explícita de custos**. AWS CLI v2, credenciais temporárias configuradas com AWS SSO ou perfil, Terraform, Session Manager plugin (se CLI), Git Bash/WSL. A conta deve permitir IAM, EC2, SSM e CloudWatch. VocLabs pode bloquear operações por SCP; jamais tente contornar. Verifique com `aws sts get-caller-identity` sem publicar a saída.

## 1. Provisionamento autorizado
Em `infra/`, copie `terraform.tfvars.example` para `terraform.tfvars`, confirme região e AZ e mude `deploy=true`, `cost_acknowledgment="I_ACCEPT_AWS_CHARGES"`. Execute `terraform init`, `terraform plan -out=approved.tfplan`, revise todos os recursos/custos e, só com autorização, `terraform apply approved.tfplan`. Mantenha deploy=true e o estado local até a limpeza. Obtenha ID da instância e do volume via `terraform output`. Não compartilhe o state. Use Console EC2 > Connect > Session Manager. Se a sessão estiver indisponível, verifique IAM, agente SSM, DNS, rota e HTTPS.
## 2. Preparar fonte
Copie o conteúdo de scripts/prepare-data.sh e scripts/verify-restore.sh para arquivos na instância Linux (por exemplo, editor via sessão). Compare o ID do volume no console com os caminhos:
```bash
ls -l /dev/disk/by-id/ | grep Amazon_Elastic_Block_Store
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,SERIAL
```
Selecione o caminho /dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_vol... com ID correspondente ao volume novo, nunca raiz. Execute `sudo bash prepare-data.sh <caminho-confirmado> --format-empty-volume`. O script exige disco sem partição, montagem ou assinatura. Anote SHA-256 retornado. Se necessário persistir a montagem, use UUID obtido com blkid (não obrigatório); não use o mesmo UUID para original e clone em fstab.
## 3. Backup consistente
Na instância: pare qualquer escritor do volume, confirme `sudo sync`, execute `sudo umount /mnt/data-store`. Não prossiga se falhar. No Git Bash local:
```bash
export AWS_REGION=us-west-2
export ALLOW_AWS_CHARGES=I_ACCEPT_AWS_CHARGES
export WRITES_QUIESCED=YES
bash scripts/backup.sh VOL_ID --execute
```
Substitua VOL_ID pelo ID de saída do Terraform. Aguarde conclusão. Se o waiter falhar, anote o ID emitido em stderr e verifique o estado do snapshot antes de repetir. Remonte a fonte usando caminho confirmado; retome escritores. Anote início, horário do snapshot e fim; registre a duração, não presuma SLA.
## 4. Simular perda e restaurar
Somente no volume acadêmico: `mountpoint -q /mnt/data-store && sudo rm /mnt/data-store/file.txt`. Confirme que o arquivo não existe. No Windows/Git Bash, rode `bash scripts/restore.sh SNAP_ID us-west-2a --execute`. Aguarde volume disponível. No Console EC2, confira o ID e tags do novo volume, escolha a instância de teste na mesma AZ, associe como /dev/sdg. Nunca formate o clone. Confira o novo caminho by-id na instância.
```bash
sudo mkdir -p /mnt/data-store2
sudo mount -o ro,noload <caminho-restaurado-confirmado> /mnt/data-store2
sudo bash verify-restore.sh /mnt/data-store2 HASH_ORIGINAL
cat /mnt/data-store2/file.txt
```
Substitua HASH_ORIGINAL pelo SHA-256 anotado. O uso de ro,noload é apropriado para ext4/ext3 com origem desmontada; se precisar replay de journal, investigue antes de montar. Resultado esperado: PASS e texto original. Anote horário final e calcule RTO observado (tempo desde início da recuperação até validação) e RPO observado (idade do último ponto de backup no momento da falha). Não confunda RPO com frequência de backup, nem presuma RTO garantido.
## 5. Monitoramento
Console CloudWatch > Alarms: verifique o alarme StatusCheckFailed da instância. Não há SNS nem entrega de notificações; este é um indicador de saúde EC2, não prova de integridade de backup. O sucesso de backup é validado pelo waiter e o da recuperação pelo hash.
## 6. Limpeza obrigatória
Desmonte /mnt/data-store2 e /mnt/data-store na instância. No console, desassocie e exclua o volume restaurado (criado pelo script), exclua o snapshot acadêmico (criado pelo script). Confirme IDs e tags. Não exclua dados de outros projetos. Rode `terraform destroy` em infra com o mesmo state/variáveis; revise a lista antes de confirmar. Verifique console de EC2, volumes, snapshots, alarmes, VPC e IAM e o relatório de custos posterior. Parar EC2 não elimina custos de volumes/snapshots. No VocLabs encerre o ambiente conforme as regras.

## 7. Medição automatizada v1.1.0
Use o [guia de métricas](recovery-metrics.md): registre o ponto consistente, a falha e os objetivos, automatize o registro de início e disponibilidade, confirme associação e valide o volume restaurado e SHA-256. Os tempos de simulação não representam AWS real.
