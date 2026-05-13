# 🔒 Guia de Autenticação - FilaPro

Implementação completa de autenticação com JWT, permissões e auditoria.

## 📋 O que foi adicionado

✅ **Autenticação JWT** - Tokens seguros e expiráveis
✅ **Login/Logout** - Interface de autenticação
✅ **Admin User** - Gerenciamento de administradores
✅ **Permissões** - Apenas admin pode executar ações críticas
✅ **Logs de Auditoria** - Rastreamento completo de ações
✅ **Senha Segura** - Hash com werkzeug
✅ **Token Revocation** - Logout efetivo

---

## 🚀 Primeiro Uso

### 1️⃣ Admin Padrão

Na primeira execução, um admin padrão é criado automaticamente:

```
Usuário: admin
Senha: <definir-no-ambiente>
```

**⚠️ IMPORTANTE**: Mude a senha na primeira login!

### 2️⃣ Acessar Sistema

1. Abra `http://localhost:8000`
2. Será redirecionado para `login.html`
3. Use credenciais padrão
4. Após login, será redirecionado para `index.html`

### 3️⃣ Mudar Senha (Recomendado)

```bash
# Via API
POST /api/auth/mudar-senha
{
    "senha_atual": "<senha_atual>",
    "senha_nova": "sua-nova-senha-forte"
}
```

---

## 🔐 Fluxo de Autenticação

```
┌─────────────────┐
│   Página Login  │
│  (login.html)   │
└────────┬────────┘
         │ (1) POST /api/auth/login
         │     {username, password}
         ↓
┌─────────────────┐
│  Backend Flask  │
│  Valida & Gera  │
│   JWT Token     │
└────────┬────────┘
         │ (2) Retorna token
         ↓
┌─────────────────┐
│ localStorage    │
│ (token + user)  │
└────────┬────────┘
         │ (3) Redireciona
         ↓
┌─────────────────┐
│  index.html     │
│ (Dashboard)     │
└────────┬────────┘
         │ (4) Envia token em cada requisição
         │     Authorization: Bearer <token>
         ↓
┌─────────────────┐
│ Endpoints       │
│ Protegidos      │
└─────────────────┘
```

---

## 📡 Endpoints de Autenticação

### Login

```http
POST /api/auth/login
Content-Type: application/json

{
    "username": "admin",
    "password": "<senha_admin>"
}
```

**Resposta (200 OK):**
```json
{
    "mensagem": "Login bem-sucedido",
    "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "usuario": {
        "id": 1,
        "username": "admin"
    }
}
```

### Obter Perfil

```http
GET /api/auth/me
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Resposta (200 OK):**
```json
{
    "id": 1,
    "username": "admin",
    "email": "admin@filapro.local",
    "role": "admin"
}
```

### Mudar Senha

```http
POST /api/auth/mudar-senha
Authorization: Bearer <token>
Content-Type: application/json

{
    "senha_atual": "<senha_atual>",
    "senha_nova": "nova-senha-forte"
}
```

### Logout

```http
POST /api/auth/logout
Authorization: Bearer <token>
```

---

## 📋 Endpoints de Auditoria

### Obter Logs

```http
GET /api/audit/logs?limite=100&acao=CHAMAR_PROXIMO
Authorization: Bearer <token>
```

**Resposta:**
```json
{
    "total": 5,
    "logs": [
        {
            "id": 1,
            "admin_id": 1,
            "acao": "CHAMAR_PROXIMO",
            "recurso": "FILA",
            "detalhes": "{\"usuario\": \"João\", \"fila_id\": 5}",
            "ip_address": "127.0.0.1",
            "timestamp": "2024-05-11 15:30:00"
        }
    ]
}
```

### Obter Relatório

```http
GET /api/audit/relatorio?data_inicio=2024-05-01&data_fim=2024-05-31
Authorization: Bearer <token>
```

**Resposta:**
```json
{
    "relatorio": [
        {
            "admin_id": 1,
            "acao": "CHAMAR_PROXIMO",
            "total": 15,
            "ultima_acao": "2024-05-11 16:00:00"
        }
    ],
    "gerado_em": "2024-05-11T16:05:00"
}
```

---

## 🛡️ Endpoints Protegidos

### Agora Requerem Autenticação:

- ✅ `POST /api/fila/proxima` - Chamar próximo
- ✅ `DELETE /api/fila/cancelar/<id>` - Remover da fila
- ✅ `POST /api/excel/exportar` - Exportar Excel
- ✅ `POST /api/excel/importar` - Importar Excel

### Ainda Públicos:

- ❌ `GET /api/fila` - Ver fila
- ❌ `POST /api/fila/adicionar` - Entrar na fila
- ❌ `GET /api/historico` - Ver histórico
- ❌ `GET /api/notificacoes/stream` - Canal SSE de notificações in-app

---

## 📊 Ações Registradas em Auditoria

| Ação | Recurso | Detalhes |
|------|---------|----------|
| `CHAMAR_PROXIMO` | FILA | usuario, fila_id |
| `REMOVER_FILA` | FILA | usuario, fila_id |
| `EXPORTAR_EXCEL` | EXCEL | arquivo |
| `IMPORTAR_EXCEL` | EXCEL | adicionados |

---

## 🔑 Como Usar o Token no Frontend

```javascript
// 1. Obter token após login
const token = localStorage.getItem('token');

// 2. Criar headers autenticados
const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
};

// 3. Fazer requisição protegida
const res = await fetch('http://localhost:5000/api/fila/proxima', {
    method: 'POST',
    headers: headers
});
```

---

## 🔒 Segurança

### Boas Práticas Implementadas

✅ **Senhas com Hash** - bcrypt via werkzeug
✅ **JWT Token** - Expiração em 24h
✅ **Token Revocation** - Logout efetivo no banco
✅ **CORS Habilitado** - Para frontend
✅ **Validação de Input** - Em todos endpoints
✅ **Auditoria Completa** - Todas ações registradas

### Recomendações para Produção

⚠️ **OBRIGATÓRIO**:
1. Mude `SECRET_KEY` em `.env`
2. Configure HTTPS
3. Implemente refresh tokens
4. Adicione rate limiting
5. Configure firewall

---

## 🐛 Troubleshooting

### "Token inválido"
- Verifique se token foi copiado corretamente
- Verifique validade (24 horas)
- Tente fazer login novamente

### "Acesso negado"
- Verifique se você é admin
- Verifique token em Authorization header
- Confira formato: `Bearer <token>`

### "Senha incorreta"
- Verifique se é admin default ou foi alterada
- Defina via `ADMIN_INITIAL_PASSWORD` no ambiente.
- Diferencie maiúsculas/minúsculas

---

## 📝 Exemplo de Fluxo Completo

```bash
# 1. Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
    -d '{"username": "admin", "password": "<senha_admin>"}'

# Resposta:
# {
#   "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
#   "usuario": {"id": 1, "username": "admin"}
# }

# 2. Usar token em requisição protegida
TOKEN="eyJ0eXAiOiJKV1QiLCJhbGc..."

curl -X POST http://localhost:5000/api/fila/proxima \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json"

# Resposta:
# {"mensagem": "João agora está usando", "usuario": "João"}

# 3. Logout
curl -X POST http://localhost:5000/api/auth/logout \
  -H "Authorization: Bearer $TOKEN"

# Resposta:
# {"mensagem": "Logout bem-sucedido"}
```

---

**Sistema de autenticação implementado e funcionando! 🔐**
