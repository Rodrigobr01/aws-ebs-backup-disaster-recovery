# Segurança / Security

- EC2: IMDSv2 obrigatório, EBS criptografado, sem regras de entrada, acesso SSM; role restrita à política gerenciada AmazonSSMManagedInstanceCore.
- IPv4 público para alcançar serviços AWS por HTTPS; sem portas de entrada. VPC privada com endpoints seria evolução, com custos adicionais.
- A operação de snapshots ocorre pelo operador local, não pela instância. O exemplo IAM JSON é um ponto de partida: substitua REGION/ACCOUNT_ID, revise com administrador e IAM Access Analyzer. Describes exigem escopo global; criação condicionada à tag Project e criptografia do restore. Valide política e eventual necessidade de KMS grants na conta antes de uso. Não inclui permissões de implantação Terraform, SSM interativo, attach/detach ou exclusão: reserve essas ações para um operador autorizado separado. Não foi aplicada/testada com IAM real.
- Sem chaves AWS no código, sem segredos na CI, sem apply automático. State e tfvars privados.
- Snapshot não é imutabilidade: retenção, segregação de contas, cópia regional e auditoria CloudTrail são melhorias futuras. O processo é manual sob demanda; sem política DLM/agenda. RTO/RPO medidos, não garantidos.
- O backup exige origem sem escritas e preferencialmente desmontada; flag significa declaração do operador, não prova de quiescência. Validação SHA-256 confirma o arquivo de teste, não todos os dados.
- Retenção recomendada para estudo: manter apenas snapshot necessário até validar ou limpar; nunca automatizar deleção sem política aprovada.

EN: Encrypted EBS and IMDSv2, inbound-free security group, SSM-only instance role, project-tagged operator policy template requiring validation (and possible KMS permissions). Deployment, attach and deletion permissions are separate. No secrets, automatic apply or unapproved retention. Single-AZ manual backup; production DR needs cross-region/account, immutable retention, app-consistent backups and formal RTO/RPO testing.
