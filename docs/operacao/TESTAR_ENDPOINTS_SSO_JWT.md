# 🧪 Teste dos Endpoints SSO + JWT

## Pré-requisitos

1. **Variáveis de ambiente configuradas** (.env):
   - ✅ JWT_TOKEN_SIGNING_KEY
   - ✅ SSO_BASE_URL
   - ✅ ENABLE_JWT_DEBUG=true

2. **Servidor rodando**:
   ```bash
   cd backend
   python -m flask run --host 127.0.0.1 --port 5000
   ```

## Teste 1: Login com SSO

### Request
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "usuario_teste",
    "password": "<senha_teste>",
    "system": "SISTEMA_EXEMPLO"
  }'
```

### Expected Response (200 OK)
```json
{
  "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "user": {
    "username": "usuario_teste",
    "name": "Usuário de Teste",
    "email": "usuario_teste@example.com",
    "permissions": ["USUARIO"]
  }
}
```

### Possíveis Erros

| Código | Erro | Causa |
|--------|------|-------|
| 400 | Username/password obrigatórios | Falta de campos |
| 401 | Credenciais inválidas | SSO não autenticou |
| 429 | Muitas tentativas | Rate limiting ativo |
| 503 | Erro SSO | Endpoint SSO inativo |
| 504 | SSO timeout | Endpoint demorado |

---

## Teste 2: Validar Token

### Request
```bash
TOKEN="eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."

curl -X GET http://localhost:5000/api/auth/validate \
  -H "Authorization: Bearer $TOKEN"
```

### Expected Response (200 OK)
```json
{
  "valid": true
}
```

### Token Inválido (401)
```bash
curl -X GET http://localhost:5000/api/auth/validate \
  -H "Authorization: Bearer invalid-token"
```

Response (401):
```json
{
  "valid": false
}
```

---

## Teste 3: Obter Usuário Autenticado

### Request
```bash
TOKEN="eyJ0eXAi..."

curl -X GET http://localhost:5000/api/auth/user \
  -H "Authorization: Bearer $TOKEN"
```

### Expected Response (200 OK)
```json
{
  "username": "joao",
  "permissions": ["USUARIO"]
}
```

### Sem Token (401)
```bash
curl -X GET http://localhost:5000/api/auth/user
```

Response (401):
```json
{
  "error": "Token não fornecido"
}
```

---

## Teste 4: Logout

### Request
```bash
TOKEN="eyJ0eXAi..."

curl -X POST http://localhost:5000/api/auth/logout \
  -H "Authorization: Bearer $TOKEN"
```

### Expected Response (200 OK)
```json
{
  "message": "Logout realizado com sucesso"
}
```

---

## Teste 5: Renovar Token

### Request
```bash
TOKEN="eyJ0eXAi..."

curl -X POST http://localhost:5000/api/auth/refresh \
  -H "Authorization: Bearer $TOKEN"
```

### Expected Response (200 OK)
```json
{
  "token": "eyJ0eXAi... (novo token com validade estendida)"
}
```

---

## Teste 6: Rate Limiting

### Simular 5 falhas para ativar bloqueio

```bash
for i in {1..6}; do
  curl -X POST http://localhost:5000/api/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username":"usuario_teste","password":"senha_incorreta"}'
  echo ""
done
```

### Expected
- Tentativas 1-5: `401 Unauthorized`
- Tentativa 6: `429 Too Many Requests`

---

## Teste 7: Debug Mode

Se `ENABLE_JWT_DEBUG=true` no .env, você verá logs:

### Terminal Output
```
🔑 Iniciando login para usuario_teste
✅ JWT local gerado para usuario_teste
✅ Login bem-sucedido para usuario_teste
```

### Útil para diagnosticar:
- Fluxo SSO
- Geração de JWT
- Validação de token
- Timeouts

---

## Teste com Postman

### 1. Collection Setup

Criar environment com:
```
{
  "base_url": "http://localhost:5000",
  "token": ""
}
```

### 2. Request: Login
```
POST {{base_url}}/api/auth/login

Body (JSON):
{
  "username": "usuario_teste",
  "password": "<senha_teste>",
  "system": "SISTEMA_EXEMPLO"
}

Tests (salvar token):
var jsonData = pm.response.json();
pm.environment.set("token", jsonData.token);
```

### 3. Request: User Info
```
GET {{base_url}}/api/auth/user

Headers:
Authorization: Bearer {{token}}
```

### 4. Request: Validate
```
GET {{base_url}}/api/auth/validate

Headers:
Authorization: Bearer {{token}}
```

### 5. Request: Logout
```
POST {{base_url}}/api/auth/logout

Headers:
Authorization: Bearer {{token}}
```

---

## Teste de Expiração de Token

### Modificar JWT_TOKEN_EXPIRATION_HOURS para teste rápido

No `.env`:
```
JWT_TOKEN_EXPIRATION_HOURS=0.001  # ~3.6 segundos
```

### Fluxo
1. Fazer login
2. Validar token (deve passar)
3. Aguardar 4 segundos
4. Validar token novamente (deve falhar com 401)

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"joao","password":"Senha@123"}' \
  | grep -o '"token":"[^"]*' | cut -d'"' -f4)

echo "Token gerado: $TOKEN"

# Validar agora
curl -X GET http://localhost:5000/api/auth/validate \
  -H "Authorization: Bearer $TOKEN"

# Aguardar expiração
sleep 5

# Validar depois
curl -X GET http://localhost:5000/api/auth/validate \
  -H "Authorization: Bearer $TOKEN"
```

---

## Verificar Debug Logs

### Terminal durante teste

```bash
cd backend
ENABLE_JWT_DEBUG=true python -m flask run
```

Você verá:
```
═══════════════════════════════════════════════════════════
🔐 Configuração SSO + JWT Carregada
═══════════════════════════════════════════════════════════

📍 SSO:
  Base URL: https://sso.exemplo.com
  Endpoint: /auth/login
  Sistema: SISTEMA_EXEMPLO
   Timeout: 8s
   Retries: 0

🔑 JWT:
  Issuer: https://api.exemplo.com
   Expiracao: 8h

🌐 CORS:
   Origens: ['http://localhost:8000', 'http://localhost:5173']
```

---

## Troubleshooting

### ❌ "Token não fornecido"
- Verifique se Authorization header foi enviado
- Formato correto: `Authorization: Bearer <token>`

### ❌ "Token inválido ou expirado"
- JWT expirou (verifique JWT_TOKEN_EXPIRATION_HOURS)
- Token foi modificado
- Chave de assinatura mudou

### ❌ "SSO indisponível"
- Verifique se o `SSO_BASE_URL` configurado está acessível
- Verifique timeout (SSO_TIMEOUT_SECONDS=8)
- Verifique endpoint path configurado em `SSO_LOGIN_ENDPOINT`

### ❌ CORS Error
- Verifique ALLOWED_ORIGINS no .env
- Asegure que seu cliente está na lista

### ✅ Rate limiting bloqueando?
- Aguarde LOGIN_LOCK_SECONDS (padrão 900s = 15 min)
- Ou reinicie o servidor para limpar estado em memória

---

## Próximos Passos

Após confirmar que endpoints funcionam:

1. ✅ Testar cada endpoint (este documento)
2. ⏳ Implementar frontend (authService.js, AuthContext.js)
3. ⏳ Integrar com axios interceptor
4. ⏳ Teste E2E no browser

---

## Links Úteis

- JWT Debugger: https://jwt.io
- Postman Collection Editor: https://www.postman.com
- Curl Tutorial: https://curl.se
