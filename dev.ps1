# Starts the whole app: see dev.py for what it does.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 dev.py @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python dev.py @args
} else {
    Write-Host "Python 3.10 or newer is required and was not found on PATH." -ForegroundColor Red
    exit 1
}
exit $LASTEXITCODE
