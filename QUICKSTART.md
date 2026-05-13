# Quickstart — FilaPro

## Opção A: Windows (tudo em um clique)

```bat
iniciar-tudo.bat
```

Esse script instala dependências, inicializa o banco e sobe o backend automaticamente.

---

## Opção B: Manual (qualquer OS)

### 1. Instalar dependências

```bash
pip install -r backend/requirements.txt
```

### 2. Configurar ambiente

```bash
cp backend/.env.example backend/.env
```

Abra `backend/.env` e preencha no mínimo:

```env
JWT_TOKEN_SIGNING_KEY=sua-chave-com-pelo-menos-32-caracteres
SECRET_KEY=outra-chave-forte-aqui
ADMIN_INITIAL_PASSWORD=SenhaForte@2026
SSO_BASE_URL=https://sso.exemplo.com   # URL do seu provedor SSO
SSO_SYSTEM_NAME=SISTEMA_EXEMPLO
```

> Em desenvolvimento (`APP_ENV=development`), o backend aceita um token de teste quando o SSO não está disponível.

### 3. Inicializar banco e subir backend

```bash
python init_db.py
cd backend
python app.py
```

API: `http://127.0.0.1:5000/api/health`

### 4. Servir o frontend (outro terminal)

```bash
cd frontend
python -m http.server 8000
```

Frontend: `http://127.0.0.1:8000`

---

## Verificação rápida

```bash
# Health check
curl http://127.0.0.1:5000/api/health

# Login admin (requer SSO configurado ou APP_ENV=development)
curl -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"<sua-senha>"}'
```

---

## Testes

```bash
# Smoke test (sem servidor real)
python scripts/testes/sqlite_smoke_test.py

# Testes de segurança
python scripts/testes/test_auth_security.py

# E2E completo (servidor deve estar rodando)
$env:E2E_ADMIN_USER='admin'
$env:E2E_ADMIN_PASSWORD='<sua-senha>'
python scripts/testes/validate.py
```

---

## Próximos passos

- Guia operacional completo: [docs/operacao/GUIA_FUNCIONAMENTO_APLICATIVO.md](docs/operacao/GUIA_FUNCIONAMENTO_APLICATIVO.md)
- Guia técnico do código: [docs/operacao/GUIA_CODIGO.md](docs/operacao/GUIA_CODIGO.md)
- Checklist de go-live: [docs/operacao/CHECKLIST_GO_LIVE.md](docs/operacao/CHECKLIST_GO_LIVE.md)
