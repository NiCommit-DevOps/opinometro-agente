# Uso: .\iniciar.ps1 backend | frontend | semilla | tests
param([ValidateSet('backend', 'frontend', 'semilla', 'tests')][string]$Modo = 'backend')
$ErrorActionPreference = 'Stop'

$backend = Join-Path $PSScriptRoot 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Falta backend\.venv. Sigue los pasos de instalacion del README.md.'
}
$env:NLTK_DATA = Join-Path $backend '.venv\nltk_data'
$env:PYTHONIOENCODING = 'utf-8'

# El modelo necesita importar src.nlp, por eso todo corre desde backend/
Push-Location -LiteralPath $backend
try {
    switch ($Modo) {
        'backend'  { & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 }
        'frontend' { & $python -m http.server 5173 --bind 127.0.0.1 --directory (Join-Path $PSScriptRoot 'frontend') }
        'semilla'  { & $python -m app.semilla }
        'tests'    { & $python -m pytest -q }
    }
}
finally { Pop-Location }
exit $LASTEXITCODE
