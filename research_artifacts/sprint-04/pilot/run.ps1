# Runs the pilot with the Anthropic API key from the DPAPI store of claude-api.ps1.
# The key is decrypted straight into this process's environment and removed afterwards.
# Do NOT call `claude-api.ps1 -PrintKey` here: it writes via [Console]::Out, which bypasses
# the pipeline, so `$x = & claude-api.ps1 -PrintKey` prints the key instead of capturing it.
#   .\run.ps1 --estimate
#   .\run.ps1 --allow-destructive --model claude-opus-5-5
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$keyFile = Join-Path $env:LOCALAPPDATA 'claude-api\key.dpapi'
if (-not (Test-Path $keyFile)) { throw "No stored key: run 'claude-api -SetKey' first." }
$secure = Get-Content $keyFile | ConvertTo-SecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $env:ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
$env:UV_PROJECT_ENVIRONMENT = '.venv'
$ErrorActionPreference = 'Continue'  # SDK warnings on stderr must not abort the run (PowerShell 5.1)
try { uv run python -X utf8 -m p2sql_pilot.run @args }
finally { Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue }
