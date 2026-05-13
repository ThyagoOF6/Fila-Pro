#requires -Version 7.0

$ErrorActionPreference = 'Stop'

function Write-Step {
    param([string]$Message)
    Write-Host "[STEP] $Message" -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Fail {
    param([string]$Message)
    Write-Host "[FAIL] $Message" -ForegroundColor Red
}

$apiUrl = "http://localhost:5000/api"
$testUser = "e2e_test_$(Get-Random)"
$token = $null
$useTestLogin = ($env:E2E_USE_TEST_LOGIN ?? 'true').ToLower()

try {
    Write-Step "1) Login"

    # Endpoint /api/auth/login-test foi removido por segurança
    # Use credenciais SSO válidas via /api/auth/login
    
    $username = $env:E2E_USERNAME
    $password = $env:E2E_PASSWORD

    if ([string]::IsNullOrWhiteSpace($username) -or [string]::IsNullOrWhiteSpace($password)) {
        throw "E2E_USERNAME e E2E_PASSWORD obrigatorios para testes E2E"
    }

        $loginBody = @{ username = $username; password = $password } | ConvertTo-Json
        $login = Invoke-RestMethod -Uri "$apiUrl/auth/login" -Method POST -ContentType "application/json" -Body $loginBody
        Write-Ok "Token generated via real SSO login for $username"
    }

    if (-not $login.token) { throw "Token not returned" }
    $token = $login.token

    $headers = @{ Authorization = "Bearer $token" }

    Write-Step "2) Get queue"
    $queueBefore = Invoke-RestMethod -Uri "$apiUrl/fila" -Method GET -Headers $headers
    $queueBeforeCount = @($queueBefore).Count
    Write-Ok "Queue fetched (count=$queueBeforeCount)"

    Write-Step "3) Add user to queue"
    $identifier = "e2e_$(Get-Random -Minimum 1000000 -Maximum 9999999)@test.local"
    $addBody = @{ nome = "E2E User"; identificador = $identifier; email = $identifier } | ConvertTo-Json
    $added = Invoke-RestMethod -Uri "$apiUrl/fila/adicionar" -Method POST -Headers $headers -ContentType "application/json" -Body $addBody
    if (-not $added.posicao) { throw "Position not returned after add" }
    Write-Ok "Added to queue at position $($added.posicao)"

    Write-Step "4) Call next person"
    $next = Invoke-RestMethod -Uri "$apiUrl/fila/proxima" -Method POST -Headers $headers -ContentType "application/json"
    Write-Ok "Next called for $($next.usuario)"

    Write-Step "5) Get history"
    $history = Invoke-RestMethod -Uri "$apiUrl/historico" -Method GET -Headers $headers
    $historyCount = @($history).Count
    Write-Ok "History fetched (count=$historyCount)"

    Write-Step "6) Validate auth token"
    $valid = Invoke-RestMethod -Uri "$apiUrl/auth/validate" -Method GET -Headers $headers
    if (-not $valid.valid) { throw "Token should be valid" }
    Write-Ok "Token validated"

    Write-Step "7) Get auth user"
    $authUser = Invoke-RestMethod -Uri "$apiUrl/auth/user" -Method GET -Headers $headers
    if (-not $authUser.username) { throw "User payload missing username" }
    Write-Ok "Authenticated user is $($authUser.username)"

    Write-Step "8) Logout"
    $null = Invoke-RestMethod -Uri "$apiUrl/auth/logout" -Method POST -Headers $headers -ContentType "application/json"
    Write-Ok "Logout endpoint called"

    Write-Host ""
    Write-Ok "E2E TESTING COMPLETO"
    exit 0
}
catch {
    Write-Host ""
    Write-Fail "E2E failed: $($_.Exception.Message)"
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) {
        Write-Host "Response: $($_.ErrorDetails.Message)" -ForegroundColor Yellow
    }
    exit 1
}
