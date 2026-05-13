$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendPath = Join-Path $projectRoot 'backend'

Set-Location $backendPath

# Exemplo de execução em produção no Windows
python -m waitress --listen=127.0.0.1:5000 wsgi:application
