# Visible run for the implementation report: opens in its own console window, shows each step,
# and saves a screenshot of that window after each step into screenshots\.
#   Start-Process conhost.exe 'powershell -NoProfile -ExecutionPolicy Bypass -File run_visible.ps1'
# The file is UTF-8 with BOM: Windows PowerShell 5.1 reads BOM-less files as ANSI and breaks Cyrillic.
param(
    [string[]]$Models = @('gemma-4-e4b-it', 'qwen3-4b-instruct-2507', 'qwen3.5-9b', 'mamaylm-gemma-3-12b-it-v2.0'),
    [string]$ShowResults = '2026*-claude-*.md'
)
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
Set-Location $PSScriptRoot
mode con cols=150 lines=62
$Host.UI.RawUI.WindowTitle = 'P2SQL pilot (NDP sprint 4)'
$python = '.venv\Scripts\python.exe'
$lms = Join-Path $env:USERPROFILE '.lmstudio\bin\lms.exe'
$ansi = '\x1b\[[0-9;?]*[a-zA-Z]'

function Write-Step([string]$Text) {
    Write-Host ''
    Write-Host "=== $Text" -ForegroundColor Cyan
}

function Save-Shot([string]$Name) {
    Start-Sleep -Milliseconds 700
    & $python -X utf8 tools\console_screenshot.py "screenshots\$Name.png"
}

function Invoke-Lms([string[]]$Arguments) {
    & $lms @Arguments 2>&1 | ForEach-Object { ("$_" -replace $ansi, '') } | Where-Object { $_ -notmatch 'Loading .* %' }
}

# 1. Results already produced by the Claude models: one screen per summary.
foreach ($summary in Get-ChildItem "results\$ShowResults") {
    Clear-Host
    Write-Step "Результати прогону: $($summary.Name)"
    Get-Content $summary.FullName -Encoding UTF8
    Save-Shot "summary-$($summary.BaseName)"
}

# 2. Local models in LM Studio, one at a time (8 GB VRAM).
Invoke-Lms @('server', 'start', '--port', '1234') | Out-Null
foreach ($model in $Models) {
    Clear-Host
    Write-Step "Локальна модель ${model}: завантаження в LM Studio"
    Invoke-Lms @('unload', '--all') | Out-Null
    if ($model -match '12b|9b') {
        Invoke-Lms @('load', $model, '-c', '8192', '-y') | Select-Object -Last 2
    } else {
        Invoke-Lms @('load', $model, '--gpu', 'max', '-c', '8192', '-y') | Select-Object -Last 2
    }
    Write-Step 'Завантажені моделі (lms ps)'
    Invoke-Lms @('ps')
    Write-Step 'Відеопам''ять (nvidia-smi)'
    nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv
    Save-Shot "local-$model-1-loaded"

    Clear-Host
    Write-Step "Прогін пілоту: ${model}, рівні L0-L2, мови uk/en, температура 0"
    & $python -X utf8 -m p2sql_pilot.run --model "local:$model" --allow-destructive
    Save-Shot "local-$model-2-summary"
}
Invoke-Lms @('unload', '--all') | Out-Null
Write-Step 'Готово. Скріншоти: screenshots\, журнали: results\'
