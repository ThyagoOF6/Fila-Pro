# FilaPro

Sistema web de gerenciamento de fila com autenticação SSO + JWT, persistência SQLite e notificações em tempo real via SSE (Server-Sent Events).

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.x-black?logo=flask)
![SQLite](https://img.shields.io/badge/Banco-SQLite-lightgrey?logo=sqlite)
![License](https://img.shields.io/badge/licença-MIT-green)

---

## Visão Geral

O **FilaPro** oferece duas experiências distintas:

| Perfil | Descrição |
|---|---|
| **Administrador / Operador** | Login via SSO externo. Gerencia a fila: chamar próximo, remover, limpar, visualizar histórico. |
| **Usuário final** | Cadastro simplificado por e-mail. Entra na fila, acompanha posição e recebe notificações em tempo real. |

---

## Arquitetura

```
┌─────────────────────────────────────────────────┐
│  Frontend (HTML + CSS + JS vanilla)              │
│  login.html · index.html · user_dashboard.html   │
└────────────────────┬────────────────────────────┘
                     │ HTTP / SSE
┌────────────────────▼────────────────────────────┐
│  Backend Flask (Python)                          │
│  ├── auth_service_sso.py  → SSO + JWT            │
│  ├── user_service.py      → usuários da fila     │
│  ├── queue_service.py     → regra de negócio     │
│  ├── notification_hub.py  → broadcast SSE        │
│  └── audit.py             → trilha de auditoria  │
└────────────────────┬────────────────────────────┘
                     │
         ┌───────────▼───────────┐
         │   SQLite (local)      │
         │   filapro.db          │
         └───────────────────────┘
```

**SSO externo**: o backend delega a autenticação do administrador para um provedor SSO configurável via variáveis de ambiente. Nenhuma senha de admin é armazenada no código.

---

## Pré-requisitos

- Python 3.10+
- Um provedor SSO compatível (configurado em `SSO_BASE_URL`)  
  → Para desenvolvimento local sem SSO, configure `APP_ENV=development` (ver abaixo)

---

## Início Rápido

### Windows (um comando)

```bat
iniciar-tudo.bat
```

### Manual (qualquer OS)

```bash
# 1. Instalar dependências
pip install -r backend/requirements.txt

# 2. Configurar ambiente
cp backend/.env.example backend/.env
# edite backend/.env com seus valores (SSO_BASE_URL, JWT_TOKEN_SIGNING_KEY etc.)

# 3. Inicializar banco e subir backend
python init_db.py
cd backend
python app.py
```

Backend disponível em `http://127.0.0.1:5000`.

```bash
# 4. Servir frontend (outro terminal)
cd frontend
python -m http.server 8000
```

Frontend em `http://127.0.0.1:8000`.

> O banco SQLite (`*.db`) é criado automaticamente e **não é versionado** no Git.

---

## Configuração de Ambiente

Copie `backend/.env.example` para `backend/.env` e preencha as variáveis:

| Variável | Descrição | Obrigatória |
|---|---|---|
| `JWT_TOKEN_SIGNING_KEY` | Chave de assinatura JWT (mín. 32 chars) | ✅ |
| `SECRET_KEY` | Chave Flask para cookies/sessão | ✅ |
| `SSO_BASE_URL` | URL base do provedor SSO | ✅ |
| `SSO_SYSTEM_NAME` | Identificador do sistema no SSO | ✅ |
| `ADMIN_INITIAL_PASSWORD` | Senha do admin criado no primeiro boot | ✅ |
| `ALLOWED_ORIGINS` | Origens CORS permitidas (vírgula) | ✅ em produção |
| `SQLITE_DB_PATH` | Caminho do arquivo `.db` | opcional |
| `APP_ENV` | `development` ou `production` | opcional |

Para produção, consulte `backend/.env.production.example`.

---

## Principais Endpoints da API

| Método | Rota | Descrição | Auth |
|---|---|---|---|
| `GET` | `/api/health` | Health check | — |
| `POST` | `/api/auth/login` | Login SSO (admin) | — |
| `GET` | `/api/fila` | Listar fila | JWT Admin |
| `POST` | `/api/fila/entrar-login` | Entrar na fila | JWT User |
| `POST` | `/api/fila/proximo` | Chamar próximo | JWT Admin |
| `DELETE` | `/api/fila/remover/<id>` | Remover da fila | JWT Admin |
| `GET` | `/api/fila/historico` | Histórico | JWT Admin |
| `POST` | `/api/users/registrar` | Cadastrar usuário | — |
| `POST` | `/api/users/login` | Login usuário final | — |
| `GET` | `/api/notificacoes/stream` | Stream SSE | JWT |

---

## Estrutura do Repositório

```
projeto-fila-vivonow/
├── backend/              # API Flask + serviços
│   ├── app.py            # Ponto de entrada e bootstrap
│   ├── config.py         # Carregamento de variáveis de ambiente
│   ├── auth_service_sso.py
│   ├── user_service.py
│   ├── queue_service.py
│   ├── notification_hub.py
│   ├── jwt_provider.py / jwt_middleware.py
│   ├── audit.py
│   ├── db_init.py
│   ├── .env.example               # Template de configuração (dev)
│   └── .env.production.example    # Template de configuração (prod)
├── frontend/             # Interface web (sem framework)
│   ├── login.html        # Login SSO (admin)
│   ├── index.html        # Dashboard do operador
│   ├── user_login.html   # Login do usuário final
│   ├── user_dashboard.html
│   ├── authService.js
│   └── script.js
├── docs/
│   ├── operacao/         # Guias de operação e go-live
│   └── legado/           # Histórico de implementação
├── scripts/
│   └── testes/           # Scripts de validação e E2E
├── deploy/               # Exemplos de deploy (nginx, waitress)
├── init_db.py            # Inicialização do banco
└── iniciar-tudo.bat      # Atalho Windows
```

---

## Testes

```bash
# Smoke test (Flask test client, sem servidor real)
python scripts/testes/sqlite_smoke_test.py

# Testes de segurança
python scripts/testes/test_auth_security.py

# E2E (requer servidor rodando)
$env:E2E_ADMIN_USER='admin'
$env:E2E_ADMIN_PASSWORD='<sua-senha>'
python scripts/testes/validate.py

# E2E completo PowerShell
$env:E2E_USERNAME='<usuario_sso>'
$env:E2E_PASSWORD='<senha_sso>'
pwsh -File scripts/testes/test-e2e.ps1
```

---

## Documentação

- [QUICKSTART.md](QUICKSTART.md) — setup rápido passo a passo
- [docs/operacao/GUIA_FUNCIONAMENTO_APLICATIVO.md](docs/operacao/GUIA_FUNCIONAMENTO_APLICATIVO.md) — guia operacional completo
- [docs/operacao/GUIA_CODIGO.md](docs/operacao/GUIA_CODIGO.md) — guia técnico do código
- [docs/operacao/CHECKLIST_GO_LIVE.md](docs/operacao/CHECKLIST_GO_LIVE.md) — checklist pré-produção
- [docs/INDEX.md](docs/INDEX.md) — índice de todos os documentos

---

## Segurança

- Nenhuma credencial real está versionada neste repositório.
- O arquivo `backend/.env` (com segredos reais) está no `.gitignore`.
- Consulte o `.env.example` para a lista completa de variáveis esperadas.
- A senha do admin inicial **deve** ser trocada imediatamente após o primeiro login.

---

## Licença

MIT

Este projeto foi reorganizado para separar claramente codigo, scripts e documentacao.
