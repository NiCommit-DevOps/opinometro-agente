# Uso: .\iniciar.ps1 backend | agente | frontend | semilla | tests
param([ValidateSet('backend', 'agente', 'frontend', 'semilla', 'tests')][string]$Modo = 'backend')
$ErrorActionPreference = 'Stop'

$backend = Join-Path $PSScriptRoot 'backend'
$agente = Join-Path $PSScriptRoot 'agente'

function Get-Python([string]$Servicio) {
    $ruta = Join-Path $Servicio '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $ruta)) {
        throw "Falta $Servicio\.venv. Sigue los pasos de instalacion del README.md."
    }
    $ruta
}

$env:NLTK_DATA = Join-Path $backend '.venv\nltk_data'
$env:PYTHONIOENCODING = 'utf-8'

# Cada servicio corre desde su carpeta y con su propio entorno
$servicio = if ($Modo -eq 'agente') { $agente } else { $backend }
$python = Get-Python $servicio
if ($Modo -eq 'tests') { $pythonAgente = Get-Python $agente }
$codigo = 0
Push-Location -LiteralPath $servicio
try {
    switch ($Modo) {
        'backend'  { & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 }
        'agente'   { & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 }
        'frontend' { & $python -m http.server 5173 --bind 127.0.0.1 --directory (Join-Path $PSScriptRoot 'frontend') }
        'semilla'  { & $python -m app.semilla }
        'tests'    {
            Write-Host '--- Backend ---'
            & $python -m pytest -q
            $codigo = $LASTEXITCODE
            Set-Location -LiteralPath $agente
            Write-Host '--- Agente ---'
            & $pythonAgente -m pytest -q
        }
    }
    if ($LASTEXITCODE -ne 0) { $codigo = $LASTEXITCODE }
}
finally { Pop-Location }
exit $codigo
