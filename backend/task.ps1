# Navegue para o diretório do backend antes de executar este script.
# Exemplo: cd backend; .\task.ps1
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir
$env:APP_ENV='development'
$job = Start-Job -ScriptBlock { 
    Set-Location $using:scriptDir
    $env:APP_ENV='development'
    python app.py 
}

# Wait for app to start
Write-Host "Waiting for app to start..."
Start-Sleep -Seconds 5

try {
    # 2) Login via SSO (endpoint /api/auth/login-test foi removido)
    # Use credenciais SSO válidas ou configure um mock SSO para testes
    # Para fazer login, use:
    # $loginBody = @{ username = $env:E2E_USERNAME; password = $env:E2E_PASSWORD } | ConvertTo-Json
    # $loginRes = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/auth/login' -Method Post -Body $loginBody -ContentType 'application/json'
    # $token = ($loginRes.Content | ConvertFrom-Json).token

    # Para desenvolvimento, use um token JWT válido gerado localmente
    # Exemplo (não use em produção):
    Write-Host "AVISO: Endpoint /api/auth/login-test foi removido para segurança."
    Write-Host "Use credenciais SSO válidas em /api/auth/login"

    # 3) Entrar na fila
    $headers = @{ Authorization = "Bearer $token" }
    $entrarRes = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/fila/entrar-login' -Method Post -Headers $headers -SkipHttpErrorCheck
    Write-Host "--- Passo 3: Entrar na Fila ---"
    Write-Host "Status: $($entrarRes.StatusCode)"
    Write-Host "Body: $($entrarRes.Content)"

    # 4) Get Fila
    $getRes = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/fila' -Method Get -Headers $headers -SkipHttpErrorCheck
    Write-Host "--- Passo 4: Get Fila ---"
    Write-Host "Status: $($getRes.StatusCode)"
    Write-Host "Body: $($getRes.Content)"

} finally {
    Stop-Job $job
    Remove-Job $job
}
