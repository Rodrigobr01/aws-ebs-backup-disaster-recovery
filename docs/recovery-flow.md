# Fluxo de recuperação / Recovery flow

```mermaid
flowchart TD
  A[Create test file and record SHA-256] --> B[Pause writes and unmount]
  B --> C[Create snapshot]
  C --> D{Snapshot complete?}
  D -- No --> E[Inspect status; do not delete source]
  D -- Yes --> F[Remount source and simulate file loss]
  F --> G[Restore encrypted volume in same AZ]
  G --> H[Attach and mount read-only]
  H --> I{SHA-256 matches?}
  I -- Yes --> J[Record observed RPO and RTO]
  I -- No --> K[Investigate; retain evidence]
  J --> L[Clean up script resources and Terraform]
```
