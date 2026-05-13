# Checklist Go-Live — FilaPro

Use este checklist antes da entrada em produção.

## 1. Configuração de ambiente

- [ ] `APP_ENV=production`
- [ ] `FLASK_DEBUG=false`
- [ ] `ENABLE_JWT_DEBUG=false`
- [ ] `ALLOWED_ORIGINS` com domínio real (sem `localhost`)
- [ ] `COOKIE_SECURE=true`
- [ ] `SECRET_KEY` definido com valor forte (mín. 32 chars)
- [ ] `JWT_TOKEN_SIGNING_KEY` com 32+ caracteres, único por ambiente
- [ ] `SSO_BASE_URL` e `SSO_SYSTEM_NAME` apontando para produção
- [ ] `ADMIN_INITIAL_PASSWORD` com senha forte — trocar após primeiro login
- [ ] `SQLITE_DB_PATH` apontando para diretório com permissão de escrita

## 2. Segurança

- [ ] Arquivo `backend/.env` **não** está no repositório Git
- [ ] Nenhum segredo hardcoded no código-fonte
- [ ] Usuário admin inicial com senha forte e trocada após primeiro acesso
- [ ] `/api/fila/limpar` validando permissão admin

## 3. Aplicação

- [ ] Backend sobe sem erros no log
- [ ] `GET /api/health` retorna `200 OK`
- [ ] Login SSO real retorna token válido
- [ ] Endpoints protegidos retornam `401` sem token
- [ ] Endpoints protegidos retornam `200` com token válido

## 4. Fila e histórico

- [ ] Adicionar usuário na fila
- [ ] Listar fila (`GET /api/fila`)
- [ ] Chamar próximo (`POST /api/fila/proximo`)
- [ ] Remover item da fila (`DELETE /api/fila/remover/<id>`)
- [ ] Ler histórico (`GET /api/fila/historico`)

## 5. Notificação in-app (SSE)

- [ ] `/api/notificacoes/stream` conecta com token válido
- [ ] Evento aparece no frontend em tempo real ao chamar próximo
- [ ] Popup exibido no dashboard do usuário
- [ ] Som toca após ativar "Ativar som"

## 6. E2E final

```powershell
$env:E2E_ADMIN_USER = '<usuario_admin>'
$env:E2E_ADMIN_PASSWORD = '<senha_admin>'
python scripts/testes/validate.py
```

## 7. Deploy e operação

- [ ] Backend rodando via WSGI server (Waitress no Windows, Gunicorn no Linux)
- [ ] Publicado atrás de reverse proxy HTTPS (ver `deploy/nginx/filapro.conf.example`)
- [ ] Logs habilitados e monitorados
- [ ] Rotina de backup do arquivo SQLite definida (`backend/filapro.db`)
- [ ] Diretório do banco com permissão de escrita somente para o processo do app

## 8. Aprovação final

- [ ] QA aprovado
- [ ] Operação aprovada
- [ ] Responsável técnico aprovou go-live
- [ ] Janela de deploy definida
