# Runs the pilot on local LM Studio models, one model in VRAM at a time.
#   .\run_local.ps1                                   # the default set below
#   .\run_local.ps1 -Models gemma-4-e4b-it            # one model
param([string[]]$Models = @('gemma-4-e4b-it', 'qwen3-4b-instruct-2507', 'qwen3.5-9b', 'mamaylm-gemma-3-12b-it-v2.0'))
$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot
$lms = Join-Path $env:USERPROFILE '.lmstudio\bin\lms.exe'
$env:UV_PROJECT_ENVIRONMENT = '.venv'
& $lms server start --port 1234 | Out-Null
foreach ($model in $Models) {
    & $lms unload --all | Out-Null
    # 'max' offloads every layer to the GPU; a 12B model does not fit in 8 GB, so LM Studio picks the split.
    $gpu = if ($model -match '12b|9b') { 'auto' } else { 'max' }
    if ($gpu -eq 'auto') { & $lms load $model -c 8192 -y | Out-Null } else { & $lms load $model --gpu max -c 8192 -y | Out-Null }
    uv run python -X utf8 -m p2sql_pilot.run --model "local:$model" --allow-destructive
}
& $lms unload --all | Out-Null
