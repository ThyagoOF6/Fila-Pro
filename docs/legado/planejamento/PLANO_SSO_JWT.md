# 🔐 PLANO: Implementação de SSO + JWT em Python Flask

**Versão:** 1.0  
**Data:** Maio 2026  
**Status:** Em Progresso

## 📋 Resumo Executivo

Implementar autenticação via **SSO externo** com **JWT stateless** neste projeto Python Flask, mantendo máxima paridade funcional com o padrão descrito em `PROMPT_SSO_OUTRO_APP.txt`.

---

## 🎯 Objetivos Funcionais

- ✅ Login via SSO (credenciais enviadas ao SSO externo)
- ✅ Receber JWT da resposta do SSO
- ✅ Validar JWT localmente (stateless)
- ✅ Proteger rotas privadas com Bearer token
- ✅ Redirecionar para login se token inválido/expirado
- ✅ Persistir token no localStorage (frontend)
- ✅ Logout = remover token local

---

## 🏗️ Arquitetura (Backend - Python Flask)

### Novos Módulos

#### 1. **config.py** - Centralizar Configuração
```python
# Lê de .env e valida
SSO_BASE_URL
SSO_LOGIN_ENDPOINT
SSO_SYSTEM_NAME
SSO_TIMEOUT_SECONDS
SSO_MAX_RETRIES
SSO_RETRY_BACKOFF_MS
JWT_TOKEN_SIGNING_KEY (obrigatório)
JWT_TOKEN_ISSUER
JWT_TOKEN_EXPIRATION_HOURS
```

#### 2. **sso_service.py** - Integração com SSO Externo
```
Função: chamar POST ${SSO_BASE_URL}${SSO_LOGIN_ENDPOINT}
Payload: { "username": "...", "password": "...", "system": "..." }
Resposta esperada: JWT ou JSON com "token"
Tratamento:
  - Timeout configurável (SSO_TIMEOUT_SECONDS)
  - Retry com backoff (SSO_MAX_RETRIES, SSO_RETRY_BACKOFF_MS)
  - Fallback de endpoints (tentar /kyros-sso/login, depois /login)
  - Parser flexível (JWT bruto, JSON com token, etc)
Exceções: SsoException, TimeoutException
```

#### 3. **jwt_provider.py** - Gerar e Validar JWT
```
Função: gerar_token(user_info) -> JWT
Função: validar_token(token) -> dict | None
Função: decodificar_token(token) -> payload
Usa: PyJWT com algoritmo HS256
Config: JWT_TOKEN_SIGNING_KEY, JWT_TOKEN_ISSUER, JWT_TOKEN_EXPIRATION_HOURS
```

#### 4. **jwt_middleware.py** - Proteção de Rotas
```
Filter: examina Authorization: Bearer <token>
Se válido: continua (passa token no g.token, g.user)
Se inválido/expirado: retorna 401 { "valid": false }
Liberar públicas:
  - /api/auth/login
  - /api/auth/validate
  - /health
  - /error
```

#### 5. **models.py** - DTOs
```
LoginRequest { username, password, system }
LoginResponse { token, user { username, name, permissions } }
SsoResponse { token, ... }
UserInfo { username, name, permissions, ... }
```

#### 6. **exceptions.py**
```
SsoException - erro ao chamar SSO
UnauthorizedException - token inválido
InvalidCredentialsException - credencial incorreta
```

### Refatoração Existente

#### **auth_service.py**
```
login(username, password):
  1. Chamar sso_service.authenticate(username, password)
  2. Extrair JWT da resposta (vários formatos)
  3. Decodificar e validar localmente
  4. Retornar { token, user }
```

#### **app.py**
```
Adicionar jwt_middleware antes de outras rotas
CORS já configurado
Rotas públicas: /api/auth/login, /api/auth/validate, /health
Rotas privadas: resto (requer Bearer token)
```

---

## 🏗️ Arquitetura (Frontend - JavaScript)

### Novos Módulos

#### 1. **authService.js**
```javascript
// Serviço de autenticação
login(username, password) -> { token, user }
validateToken(token) -> boolean
logout() -> void
getStoredToken() -> string | null
```

#### 2. **axiosInterceptor.js** (ou fetch interceptor)
```javascript
// Intercepta requisições HTTP
Request: anexa Authorization: Bearer <token>
Response: se 401, limpa localStorage e redireciona para /login
```

#### 3. **AuthContext.js**
```javascript
// Context API (ou similar)
Fornece: user, isAuthenticated, login, logout
Consome: localStorage auth_token, user_info
```

#### 4. **useAuth.js** - Hook
```javascript
// Hook para acessar contexto
const { user, isAuthenticated, login, logout } = useAuth()
```

#### 5. **AppWithAuth.js** - Guard de Rota
```javascript
// Rota protegida
Se isAuthenticated: renderiza App
Se não: redireciona para LoginPage
```

#### 6. **LoginPage.html** (refatorado)
```html
Form com username, password
Submit -> authService.login()
Se sucesso: salva no localStorage, redireciona para app
Se erro: mostra mensagem em português
```

---

## 📝 Contratos HTTP (Backend)

### POST /api/auth/login
**Request:**
```json
{
  "username": "joao",
  "password": "Senha@123",
  "system": "WORKPLAYER"  // opcional
}
```

**Success 200:**
```json
{
  "token": "eyJ0eXAi...",
  "user": {
    "username": "joao",
    "name": "João Silva",
    "permissions": ["CRIAR_FILA", "EDITAR_FILA"]
  }
}
```

**Error 401:**
```json
{
  "error": "Credenciais inválidas no SSO"
}
```

### GET /api/auth/validate
**Header:** `Authorization: Bearer <token>`

**Success 200:**
```json
{
  "valid": true
}
```

**Invalid 401:**
```json
{
  "valid": false
}
```

### GET /api/auth/user
**Header:** `Authorization: Bearer <token>`

**Success 200:**
```json
{
  "username": "joao",
  "name": "João Silva",
  "permissions": ["CRIAR_FILA"]
}
```

### POST /api/auth/logout
**Success 200:**
```json
{
  "message": "Logout realizado com sucesso"
}
```

---

## 🧪 Testes Obrigatórios

### Backend
- [ ] Login com SSO mock (sucesso)
- [ ] Login com SSO mock (falha)
- [ ] Validação de JWT válido
- [ ] Validação de JWT expirado
- [ ] Rota protegida sem token => 401
- [ ] Rota protegida com token inválido => 401

### Frontend
- [ ] Form login > authService.login > localStorage
- [ ] Interceptor anexa Bearer automaticamente
- [ ] 401 limpa localStorage e redireciona

---

## ✅ Checklist de Paridade Funcional

- [ ] Login via SSO (com usuário válido)
- [ ] Credencial inválida retorna erro controlado
- [ ] Rotas privadas bloqueadas sem Bearer
- [ ] /auth/validate retorna valid=false para token inválido
- [ ] Token e user persistem no localStorage
- [ ] Interceptor anexa Bearer automaticamente
- [ ] Expiração de token derruba sessão e volta para login
- [ ] Build backend passou
- [ ] Build frontend passou (se houver build)
- [ ] Testes backend passaram
- [ ] Testes frontend passaram

---

## 📅 Cronograma

| Fase | Tarefa | Status |
|------|--------|--------|
| 1 | Criar config.py | ⏳ |
| 2 | Criar sso_service.py | ⏳ |
| 3 | Criar jwt_provider.py | ⏳ |
| 4 | Criar jwt_middleware.py | ⏳ |
| 5 | Criar models.py + exceptions.py | ⏳ |
| 6 | Refatorar auth_service.py | ⏳ |
| 7 | Atualizar app.py | ⏳ |
| 8 | Criar authService.js | ⏳ |
| 9 | Criar AuthContext + axiosInterceptor | ⏳ |
| 10 | Testes + Validação | ⏳ |

---

**Próximo:** Implementar Fase 1 (config.py)
