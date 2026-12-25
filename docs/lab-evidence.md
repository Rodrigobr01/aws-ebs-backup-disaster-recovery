# Evidências do laboratório original / Original lab evidence

Data: 25/12/2026, us-west-2a. Dados de conta e IDs omitidos para publicação segura. Registro textual fornecido pelo aluno, não auditado independentemente.

| Recurso | Observado |
|---|---|
| EC2 | Amazon Linux 2 |
| Root | 8 GiB, XFS, /dev/nvme0n1p1 |
| My Volume | 1 GiB, gp2, ext3, /dev/nvme1n1, /mnt/data-store |
| My Snapshot | backup de My Volume |
| Restored Volume | 1 GiB, gp2, /dev/nvme2n1, /mnt/data-store2 |

Trecho do terminal (redigido):
```text
$ cat /mnt/data-store/file.txt
some text has been written
$ sudo rm /mnt/data-store/file.txt
$ ls /mnt/data-store/file.txt
ls: cannot access '/mnt/data-store/file.txt': No such file or directory
$ cat /mnt/data-store2/file.txt
some text has been written
```
A restauração convencional funcionou apesar de uma negação SCP ao DescribeFastSnapshotRestores. O projeto novo não utiliza FSR. O encerramento do laboratório não foi confirmado. O resultado não comprova benchmark, SLA, RTO/RPO ou testes do Terraform novo.

EN: User-provided terminal evidence shows that a deleted test file was recovered from the snapshot. Account and resource IDs removed. No new deployment, SLA guarantee or measured RTO/RPO. The environment closure was not confirmed.
