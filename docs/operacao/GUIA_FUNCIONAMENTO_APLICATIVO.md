# Guia Completo de Funcionamento — FilaPro

Este documento descreve como colocar o sistema FilaPro em funcionamento em ambiente local e em servidor.

## 1. Objetivo

Garantir que o FilaPro funcione ponta a ponta com:

- Autenticação SSO + JWT
- Gerenciamento de fila com persistência SQLite
- Notificações em tempo real (SSE)
- Frontend com login e dashboard
- Validação operacional para uso real

## 2. Arquitetura Atual

| Camada | Tecnologia |
|---|---|
| Backend | Flask (Python 3.10+) |
| Banco de dados | SQLite (local, sem servidor externo) |
| Autenticação | SSO externo + JWT local |
| Frontend | HTML/CSS/JS vanilla |
| Notificações | SSE — Server-Sent Events (sem dependência externa) |

## 3. Pré-requisitos

### 3.1 Sistema

- Windows, Linux ou macOS
- Python 3.10+
- Acesso à URL do provedor SSO (para autenticação administrativa)

> Em `APP_ENV=development`, o backend opera sem SSO real.

### 3.2 Dependências Python

```bash
pip install -r backend/requirements.txt
```

## 4. Configuração de Ambiente

### 4.1 Arquivo de ambiente

```bash
cp backend/.env.example backend/.env
```

Para produção, use `backend/.env.production.example` como referência.

### 4.2 Variáveis obrigatórias

| Variável | Finalidade |
|---|---|
| `APP_ENV` | `development` ou `production` |
| `APP_HOST` | Interface de escuta (padrão `127.0.0.1`) |
| `APP_PORT` | Porta da API (padrão `5000`) |
| `FLASK_DEBUG` | `true` só em desenvolvimento |
| `ALLOWED_ORIGINS` | Origens CORS permitidas, separadas por vírgula |
| `SECRET_KEY` | Chave Flask para cookies e CSRF |
| `JWT_TOKEN_SIGNING_KEY` | Chave de assinatura JWT (mín. 32 chars) |
| `JWT_TOKEN_ISSUER` | Identificador do emissor no JWT |
| `JWT_TOKEN_EXPIRATION_HOURS` | Validade do token (padrão `8`) |
| `ADMIN_INITIAL_USERNAME` | Username do admin criado no primeiro boot |
| `ADMIN_INITIAL_PASSWORD` | Senha do admin — trocar imediatamente após primeiro login |
| `SSO_BASE_URL` | URL base do provedor SSO |
| `SSO_LOGIN_ENDPOINT` | Endpoint de login no SSO |
| `SSO_SYSTEM_NAME` | Nome do sistema no SSO |
| `SQLITE_DB_PATH` | Caminho do arquivo `.db` (padrão `backend/filapro.db`) |

### 4.3 Variáveis de segurança recomendadas

```env
COOKIE_SECURE=true        # Obrigatório em produção com HTTPS
COOKIE_SAMESITE=Lax       # Use None apenas se cross-site com HTTPS
ENABLE_JWT_DEBUG=false     # Nunca true em produção
```

## 5. Inicialização

### 5.1 Banco de dados

```bash
python init_db.py
```

Cria o arquivo SQLite com todas as tabelas necessárias. Idempotente — pode ser reexecutado sem perda de dados.

### 5.2 Backend

```bash
cd backend
python app.py
```

Verifique: `GET http://127.0.0.1:5000/api/health` deve retornar `200 OK`.

### 5.3 Frontend

```bash
cd frontend
python -m http.server 8000
```

Acesse `http://127.0.0.1:8000`.

## 6. Fluxos Principais

### 6.1 Login administrativo (SSO)

1. Operador acessa `login.html` e informa credenciais.
2. Backend (`auth_service_sso.py`) delega autenticação ao provedor SSO.
3. SSO valida e retorna confirmação.
4. Backend gera JWT local e retorna ao frontend.
5. Frontend armazena o token e redireciona para `index.html`.

### 6.2 Usuário final da fila

1. Usuário acessa `user_login.html` e informa e-mail/identificador.
2. Backend (`user_service.py`) localiza ou cria a conta automaticamente.
3. Gera `user_token` e retorna dados do perfil.
4. Usuário acessa `user_dashboard.html` e entra na fila.

### 6.3 Operação da fila

| Ação | Endpoint | Perfil |
|---|---|---|
| Ver fila atual | `GET /api/fila` | Admin |
| Entrar na fila | `POST /api/fila/entrar-login` | User |
| Chamar próximo | `POST /api/fila/proximo` | Admin |
| Remover da fila | `DELETE /api/fila/remover/<id>` | Admin |
| Ver histórico | `GET /api/fila/historico` | Admin |
| Limpar fila | `POST /api/fila/limpar` | Admin |

### 6.4 Notificações em tempo real (SSE)

1. Frontend abre `EventSource` em `/api/notificacoes/stream?token=<jwt>`.
2. Backend valida o token e inscreve o cliente no `notification_hub`.
3. Qualquer mudança na fila publica um evento para todos os clientes inscritos.
4. Frontend exibe popup e toca som (se habilitado pelo usuário).

## 7. Produção

### 7.1 Usando Waitress (Windows)

```powershell
pip install waitress
waitress-serve --port=5000 wsgi:app
```

### 7.2 Usando Gunicorn (Linux/macOS)

```bash
pip install gunicorn
gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 4 wsgi:app
```

> Use apenas 1 worker com threads, pois o SSE (`notification_hub`) é in-process e não é compartilhado entre processos.

### 7.3 Nginx como proxy reverso

Use o template em `deploy/nginx/filapro.conf.example` como ponto de partida.

## 8. Backup do banco

O banco SQLite fica em `SQLITE_DB_PATH` (padrão `backend/filapro.db`). Para backup:

```bash
cp backend/filapro.db backup/filapro_$(date +%Y%m%d).db
```

## 9. Checklist antes de ir a ar

Consulte [CHECKLIST_GO_LIVE.md](CHECKLIST_GO_LIVE.md).

- MAX_LOGIN_ATTEMPTS
- LOGIN_ATTEMPT_WINDOW_SECONDS
- LOGIN_LOCK_SECONDS

## 5. Banco de Dados Oracle

## 5.1 Tabelas/estruturas esperadas

- fila_usuarios
- fila
- historico
- estruturas de autenticacao e auditoria criadas pelos modulos de auth/audit

## 5.2 Observacao importante

Antes de go-live, validar consistencia de foreign keys entre:

- fila.usuario_id
- historico.usuario_id
- tabela de usuarios da fila (fila_usuarios)

Objetivo: evitar referencia cruzada com tabelas legadas.

## 6. Execucao Local

## 6.0 Inicializacao rapida (Windows)

Na raiz do projeto, executar:

```bat
iniciar-tudo.bat
```

Se preferir, use a inicializacao manual abaixo.

## 6.1 Subir backend

No diretorio backend:

```bash
python app.py
```

Esperado:

- conexao Oracle OK
- app disponivel em http://127.0.0.1:5000

## 6.2 Subir frontend

No diretorio frontend:

```bash
python -m http.server 8000
```

Acessos:

- Admin: http://127.0.0.1:8000/login.html
- Usuario: http://127.0.0.1:8000/user_login.html

## 7. Endpoints Essenciais

## 7.1 Saude

- GET /api/health

## 7.2 Autenticacao

- POST /api/auth/login
- GET /api/auth/validate
- GET /api/auth/user
- POST /api/auth/refresh
- POST /api/auth/logout

## 7.3 Fila

- GET /api/fila
- POST /api/fila/adicionar
- POST /api/fila/proxima
- DELETE /api/fila/cancelar/<id>
- POST /api/fila/limpar (somente admin)
- GET /api/historico

## 7.4 Notificacoes em tempo real

- GET /api/notificacoes/stream?token=<jwt>

## 8. Validacao Funcional (Checklist)

## 8.1 Validacoes basicas

- [ ] /api/health retorna 200
- [ ] login funciona com SSO real
- [ ] /api/auth/validate retorna token valido
- [ ] dashboard carrega usuario autenticado

## 8.2 Fila ponta a ponta

- [ ] adicionar usuario na fila
- [ ] listar fila
- [ ] 1o da fila exibe status "USANDO APLICATIVO"
- [ ] 2o em diante exibem status "AGUARDANDO"
- [ ] se usuario estiver em 1o lugar, botao exibido = "Encerrar Sessao e Passar para Proximo"
- [ ] se usuario estiver em 2o lugar ou abaixo, botao exibido = "Sair da Fila"
- [ ] acao "Encerrar Sessao" remove o usuario da fila e chama o proximo
- [ ] acao "Sair da Fila" remove apenas o proprio usuario e reordena a fila
- [ ] consultar historico

## 8.3 SSE e notificacoes

- [ ] canal SSE conecta sem erro
- [ ] popup aparece ao receber evento
- [ ] som toca apos clicar em "Ativar som"
- [ ] reconexao funciona ao recarregar pagina

## 8.4 Regras de seguranca

- [ ] endpoint /api/fila/limpar retorna 403 para nao-admin
- [ ] CORS bloqueia origens nao autorizadas
- [ ] sem token em endpoint protegido retorna 401

## 9. E2E (Obrigatorio antes de Producao)

Executar fluxo completo com credenciais reais:

1. Login real (nao usar bypass de teste em producao)
2. Entrar na fila
3. Atualizar/consultar fila
4. Validar botao dinamico de fila (encerrar/sair)
5. Receber notificacao in-app
6. Ver historico
7. Logout

Se usar script automatizado, ele deve usar /api/auth/login real.

## 10. Go-Live (Producao)

## 10.1 Itens obrigatorios antes de subir

- [ ] APP_ENV=production
- [ ] FLASK_DEBUG=false
- [ ] ENABLE_JWT_DEBUG=false
- [ ] segredo JWT e SECRET_KEY trocados
- [ ] senha Oracle real via ambiente/secret manager
- [ ] ALLOWED_ORIGINS com dominio real
- [ ] endpoint de login-test nao exposto em producao

## 10.2 Infra recomendada

- executar backend via WSGI server
- colocar reverse proxy com HTTPS
- habilitar logs centralizados
- monitorar saude e erros

## 10.3 Smoke test pos-deploy

- [ ] /api/health OK
- [ ] login real OK
- [ ] fila OK
- [ ] SSE OK
- [ ] autorizacao admin em /api/fila/limpar OK

## 11. Problemas Comuns e Solucao

## 11.1 Erro 401 em endpoint protegido

- verificar Authorization Bearer token
- verificar expiracao do JWT
- verificar login/refresh

## 11.2 Erro Oracle (tabela/coluna)

- validar schema real no banco
- conferir se estrutura usada em fila_service bate com Oracle

## 11.3 SSE nao conecta

- validar token na query string do stream
- validar CORS
- validar se frontend esta autenticado

## 11.4 Som nao toca

- usuario precisa clicar em "Ativar som"
- alguns navegadores bloqueiam autoplay sem interacao

## 12. Definicao de Pronto para Uso

O sistema pode ser considerado pronto quando:

- checklist funcional completo aprovado
- validacao de seguranca aprovada
- E2E real aprovado
- configuracao de producao aplicada
- smoke test pos-deploy aprovado

---

Se quiser, o proximo passo ideal e criar um CHECKLIST_GO_LIVE.md com responsavel, prazo e status por item para acompanhar a entrada em producao.
