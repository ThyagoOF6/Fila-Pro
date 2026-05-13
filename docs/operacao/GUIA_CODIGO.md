# Guia Técnico do Código — FilaPro

Este documento explica o código do projeto para quem vai manter, debugar ou evoluir a aplicação.

## 1. Visão Geral da Arquitetura

Camadas principais:

- **Backend Flask**: API REST, autenticação, regra de negócio da fila, SSE.
- **SQLite**: persistência de usuários, fila, histórico, tokens e auditoria (arquivo local `filapro.db`).
- **Frontend web**: telas HTML + JS para admin e usuário final.

Fluxos de autenticação:

- Fluxo SSO administrativo: `/api/auth/*`
- Fluxo usuário final da fila: `/api/users/*`

## 2. Mapa de Pastas

| Pasta | Conteúdo |
|---|---|
| `backend/` | API Flask e todos os serviços |
| `frontend/` | Telas e scripts do navegador |
| `docs/` | Guias de operação e histórico |
| `scripts/testes/` | Validações automatizadas e E2E |
| `deploy/` | Templates de deploy (nginx, waitress) |

## 3. Backend — Arquivos Principais

### `app.py`

Ponto de entrada da API.

Responsabilidades:
- Carregar ambiente e configuração.
- Inicializar schema SQLite (`fila_usuarios`, `fila`, `historico`, `audit`, `users`).
- Registrar endpoints de autenticação SSO, auditoria e usuários finais.
- Expor endpoints da fila e health check.
- Expor stream SSE em `/api/notificacoes/stream`.

Leitura recomendada:
1. Inicialização de CORS e middleware JWT.
2. Função `init_db()` e derivadas (`init_auth_db`, `init_user_db`, `init_audit_db`).
3. Bloco de registro de endpoints (`registrar_endpoints_*`).
4. Endpoints de fila e notificações.

### `db_init.py`

Inicializa e migra o schema SQLite. Centraliza a criação de tabelas e índices. Idempotente.

### `auth_service_sso.py`

Fluxo de login SSO para a área administrativa.

Responsabilidades:
- `POST /api/auth/login` — valida credenciais no SSO externo via `sso_service.py`.
- `POST /api/auth/logout` — revoga token local.
- Decorator `@autenticacao_requerida` para endpoints protegidos por JWT Bearer.
- Rate limiting de login (proteção contra brute-force).

### `auth_service.py`

Autenticação local (admin padrão).

Responsabilidades:
- Criação do admin inicial no primeiro boot.
- `POST /api/auth/admin-login` — login direto por senha (sem SSO).
- Armazenamento e revogação de tokens na tabela `admin_tokens`.

### `user_service.py`

Fluxo de usuários finais da fila.

Responsabilidades:
- Criação e validação das tabelas `users` e `user_tokens`.
- `POST /api/users/registrar` — cadastro explícito.
- `POST /api/users/login` — login; se o usuário não existir, cria automaticamente.
- `GET /api/users/me` — dados do perfil.
- Geração e revogação de tokens de usuário.

> **Comportamento importante**: em `POST /api/users/login`, se o identificador (e-mail ou username) não existir, a conta é criada na hora. Chamadas subsequentes com o mesmo identificador reutilizam a conta existente.

### `queue_service.py`

Regra de negócio da fila.

Funções centrais:

| Função | Descrição |
|---|---|
| `obter_fila_atual()` | Retorna lista ordenada da fila ativa |
| `adicionar_na_fila()` | Insere usuário; valida duplicidade |
| `proxima_pessoa()` | Move o primeiro da fila para histórico |
| `remover_da_fila()` | Remove por ID |
| `obter_historico()` | Retorna registros atendidos |
| `limpar_fila()` | Remove todos os itens da fila ativa |

Publica eventos de notificação via `notification_hub.py` após cada operação.

### Outros módulos relevantes

| Módulo | Responsabilidade |
|---|---|
| `jwt_middleware.py` | Proteção automática de rotas `/api/*` (com exceções públicas) |
| `jwt_provider.py` | Gerar e validar JWTs (assina/verifica com `JWT_TOKEN_SIGNING_KEY`) |
| `sso_service.py` | Integração HTTP com o SSO externo |
| `notification_hub.py` | Gerência de clientes SSE inscritos e broadcast de eventos |
| `audit.py` | Trilha de auditoria — registra ações de admin com IP e timestamp |
| `config.py` | Carregamento e validação de variáveis de ambiente |
| `exceptions.py` | Exceções de negócio reutilizáveis |
| `models.py` | Dataclasses/tipos compartilhados |

## 4. Frontend — Arquivos Principais

### `authService.js`

Serviço central de autenticação no browser.

Responsabilidades:
- Login via `/api/auth/login` (SSO) ou `/api/auth/admin-login`.
- Persistência de token/usuário em `localStorage`.
- Refresh de token e logout.

### `script.js`

Tela principal do operador (`index.html`).

Responsabilidades:
- Carregar fila e histórico.
- Chamar endpoints de fila (próximo, remover, limpar).
- Abrir canal SSE e tratar notificações em tempo real.
- Atualizar UI e estados de erro/autenticação.

### Outras páginas e scripts

| Arquivo | Descrição |
|---|---|
| `login.html` | Entrada SSO do administrador |
| `user_login.html` | Login do usuário final |
| `user_dashboard.html` | Dashboard do usuário (posição na fila, notificações) |
| `authInterceptor.js` | Utilitários para chamadas autenticadas (adiciona header JWT) |
| `config.js` | URL base da API e outras constantes do frontend |

## 5. Fluxos Críticos no Código

### Login SSO (admin)

```
login.html → POST /api/auth/login
          → auth_service_sso.py → sso_service.py → SSO externo
          → jwt_provider.py gera JWT local
          → token retorna ao frontend → localStorage
```

### Login usuário final da fila

```
user_login.html → POST /api/users/login
               → user_service.py busca/cria conta
               → gera user_token
               → retorna dados do perfil + token
```

### Atualização em tempo real (SSE)

```
script.js / user_dashboard.html → EventSource /api/notificacoes/stream?token=<jwt>
                                → jwt_middleware valida token
                                → notification_hub inscreve cliente
                                → queue_service publica evento após operação
                                → frontend recebe e atualiza UI
```

## 6. Como Debugar Rápido

### Backend

```powershell
cd backend
$env:APP_ENV='development'
$env:PYTHONIOENCODING='utf-8'
python app.py
```

Validar sintaxe antes de subir:

```powershell
python -m py_compile app.py user_service.py auth_service_sso.py queue_service.py
```

Health check:

```powershell
curl.exe -s http://127.0.0.1:5000/api/health
```

### Frontend

```powershell
cd frontend
python -m http.server 8000
```

Acesse `http://127.0.0.1:8000`.

## 7. Sequência Recomendada para Novos Devs

1. Ler este guia completo.
2. Configurar `backend/.env` a partir do `.env.example`.
3. Rodar `python init_db.py` e depois `python app.py`.
4. Ler `backend/app.py` para entender o wiring geral.
5. Seguir para `auth_service_sso.py` → `user_service.py` → `queue_service.py`.
6. No frontend, ler `authService.js` → `script.js`.
7. Executar `python scripts/testes/sqlite_smoke_test.py` para confirmar funcionamento básico.

## 8. Erros Comuns

| Erro | Causa provável | Ação |
|---|---|---|
| `401` em endpoints protegidos | Token ausente ou expirado | Verificar header `Authorization: Bearer <token>` |
| `500` no login de usuário final | Inconsistência na tabela `users` | Verificar `db_init.py` e recriar o banco |
| SSE sem eventos | Token inválido na query string | Conferir logs do stream no terminal do backend |
| `ImportError` ao subir | Dependência faltando | Executar `pip install -r requirements.txt` |
| Banco travado (SQLite locked) | Múltiplas instâncias rodando | Encerrar processos Python extras |

## 9. Convenções do Projeto

- Acesso ao banco sempre via funções em `db_init.py` (nunca abrir conexão SQLite diretamente nos serviços).
- Exceções de negócio devem usar as classes em `exceptions.py`.
- Ao adicionar um endpoint novo, atualizar: este guia, `README.md`, e o teste correspondente em `scripts/testes/`.
- Contratos JSON não devem mudar sem atualização simultânea do frontend.
