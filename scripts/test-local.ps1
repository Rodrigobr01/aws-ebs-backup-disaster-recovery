$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed (run with Git Bash or WSL if Windows Python cannot execute Bash)' }
if (Get-Command terraform -ErrorAction SilentlyContinue) {
    Push-Location infra
    try {
        terraform init -backend=false
        if ($LASTEXITCODE -ne 0) { throw 'Terraform init failed' }
        terraform validate
        if ($LASTEXITCODE -ne 0) { throw 'Terraform validate failed' }
        terraform test
        if ($LASTEXITCODE -ne 0) { throw 'Terraform test failed' }
    } finally { Pop-Location }
} else { Write-Warning 'Terraform not installed; Terraform checks not run.' }
