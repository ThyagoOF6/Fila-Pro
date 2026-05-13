# Plano Detalhado de Ajuste para Subida em Produção (Servidor da Empresa)

## 1) Objetivo

Garantir que o FilaPro rode em ambiente corporativo com segurança, estabilidade e fluxo completo (admin + usuário + fila + redirecionamento ServiceNow).

## 2) Critérios de aceite (Go/No-Go)

- Login admin funcional em URL corporativa.
- Login de usuário funcional em URL corporativa.
- Fluxo de fila completo funcional: entrar, posição, chamar próximo, sair.
- Redirecionamento para ServiceNow quando o usuário estiver com status `em_uso`.
- Endpoint de saúde respondendo 200 em `/api/health`.
- Nenhuma dependência de `localhost` no frontend de produção.

---

## 3) Escopo de ajustes

### 3.1 Frontend

- Remover URL fixa de API em localhost.
- Padronizar base da API para ambiente corporativo.

### 3.2 Backend

- Configurar variáveis de ambiente de produção.
- Restringir CORS para origens reais.
- Garantir cookies de sessão seguros para o modelo de domínio escolhido.

### 3.3 Infraestrutura

- Publicar backend com servidor WSGI (não usar Flask dev server em produção).
- Publicar frontend estático com HTTPS.
- Configurar reverse proxy para `/api`.

### 3.4 Operação

- Definir backup de banco/arquivo de dados.
- Definir logs e monitoração básica.

---

## 4) Plano técnico por etapas (ordem recomendada)

## Etapa 1 — Definição de arquitetura e parâmetros

1. Definir domínio final do frontend (ex.: `filapro.empresa.com`).
2. Definir estratégia de API:
   - Modelo A (recomendado): mesmo domínio, frontend em `/` e API em `/api` via proxy.
   - Modelo B: domínios separados (ex.: frontend + `api.filapro.empresa.com`).
3. Definir certificado TLS válido para o(s) domínio(s).
4. Gerar `SECRET_KEY` forte (mínimo 32 bytes aleatórios).
5. Definir credenciais iniciais de admin (fortes e não temporárias para operação final).

## Etapa 2 — Configuração de ambiente do backend

Criar arquivo `.env` real no servidor (não versionar), usando como base `backend/.env.example`.

### Valores recomendados

- `APP_ENV=production`
- `APP_HOST=0.0.0.0`
- `APP_PORT=5000`
- `FLASK_DEBUG=false`
- `SECRET_KEY=<valor_forte>`
- `ADMIN_INITIAL_USERNAME=<admin_corporativo>`
- `ADMIN_INITIAL_EMAIL=<email_corporativo>`
- `ADMIN_INITIAL_PASSWORD=<senha_forte>`
- `ALLOWED_ORIGINS=<origens reais separadas por vírgula>`
- `COOKIE_SECURE=true`
- `COOKIE_SAMESITE=Lax` (mesmo domínio)

## Etapa 3 — Ajustes no frontend para API de produção

Trocar URL fixa de API nos arquivos:

- `frontend/script.js`
- `frontend/login.html`
- `frontend/user_login.html`
- `frontend/user_dashboard.html`

### Política de URL

- Se usar proxy no mesmo domínio: `API_URL = '/api'`
- Se usar domínio separado: `API_URL = 'https://api.seudominio.com/api'`

### Ajustes adicionais

- Atualizar mensagens de erro que citam `http://localhost:5000` para texto neutro de produção.

## Etapa 4 — Segurança de CORS e cookies

1. CORS:
   - Manter `ALLOWED_ORIGINS` somente com domínios corporativos reais.
   - Remover `localhost` e `127.0.0.1` em produção.
2. Cookies:
   - `COOKIE_SECURE=true` obrigatório em produção.
   - Mesmo domínio: `COOKIE_SAMESITE=Lax`.
   - Domínios diferentes: `COOKIE_SAMESITE=None` e HTTPS obrigatório nos dois lados.


## Etapa 6 — Reverse proxy e HTTPS

1. Publicar frontend estático em Nginx/IIS.
2. Configurar proxy de `/api` para backend interno (`127.0.0.1:5000`).
3. Forçar HTTPS.
4. Aplicar cabeçalhos de segurança (mínimo):
   - `X-Content-Type-Options`
   - `X-Frame-Options`
   - `Referrer-Policy`
   - `Content-Security-Policy` (ajustada ao frontend)

## Etapa 7 — Twilio/notificação in-app (se aplicável)

1. Configurar endpoint público HTTPS para webhook: `/api/notificacao-in-app/webhook`.
2. Atualizar webhook no console Twilio.
3. Validar envio e recebimento.
4. Se não usar notificação in-app em produção, desativar credenciais e fluxo.

## Etapa 8 — Dados, backup e continuidade

1. Garantir permissão de escrita para pasta de dados.
2. Definir backup diário do banco/arquivo de dados.
3. Criar backup antes de cada deploy.
4. Definir retenção e procedimento de restauração.

## Etapa 9 — Validação pós-deploy (checklist obrigatório)

### 9.1 Saúde

- [ ] `GET /api/health` retorna 200.

### 9.2 Funcional

- [ ] Login admin funcionando.
- [ ] Login usuário funcionando.
- [ ] Usuário entra na fila.
- [ ] Atualização de posição funcionando.
- [ ] Admin chama próximo com sucesso.
- [ ] Usuário em `em_uso` é redirecionado para ServiceNow.
- [ ] Logout admin e usuário funcionando.

### 9.3 Segurança

- [ ] Cookie com `HttpOnly` + `Secure`.
- [ ] CORS bloqueia origem não autorizada.
- [ ] `FLASK_DEBUG=false` confirmado.
- [ ] `SECRET_KEY` forte e não padrão.

### 9.4 Operação

- [ ] Serviço sobe automaticamente após reinício do servidor.
- [ ] Logs gerados corretamente.
- [ ] Monitoramento básico configurado.

## Etapa 10 — Rollback

1. Antes do deploy, criar snapshot da versão atual.
2. Backup do `.env` e dos dados.
3. Em caso de falha:
   - Reverter frontend.
   - Reverter backend.
   - Restaurar dados se necessário.
4. Meta de rollback: até 10 minutos.

---

## 5) Cronograma sugerido

### T-1 (preparação)

- Etapa 1
- Etapa 2
- Etapa 3

### T (deploy)

- Etapa 5
- Etapa 6
- Etapa 9

### T+1 (estabilização)

- Acompanhar logs e erros
- Ajustes finos de operação e segurança

---

## 6) Responsáveis recomendados

- Infra/DevOps: proxy, TLS, serviço, firewall.
- Backend: `.env`, CORS, sessão, saúde da API.
- Frontend: URL da API, validação de fluxo de tela.
- Negócio/Operação: validação final de UAT e ServiceNow.

---

## 7) Riscos e mitigação

1. Risco: sobrar `localhost` no frontend.
   - Mitigação: varredura final antes do deploy.
2. Risco: sessão não persistir por política de cookie.
   - Mitigação: alinhar `SameSite` ao modelo de domínio.
3. Risco: bloqueio de CORS da origem oficial.
   - Mitigação: validar em homologação com domínio final.
4. Risco: instabilidade por uso de servidor dev.
   - Mitigação: WSGI + serviço com reinício automático.

---

## 8) Comandos úteis de validação (pós-implantação)

### Healthcheck

```bash
curl -i https://SEU_DOMINIO/api/health
```

### Login admin (exemplo)

```bash
curl -i -X POST https://SEU_DOMINIO/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"SEU_ADMIN","password":"SUA_SENHA"}'
```

### Teste de origem (CORS)

```bash
curl -i https://SEU_DOMINIO/api/health \
  -H "Origin: https://origem-nao-autorizada.exemplo"
```

---

## 9) Entregável final esperado

- Aplicação FilaPro publicada em ambiente corporativo com HTTPS.
- API protegida por CORS restrito e cookies seguros.
- Fluxo completo de fila operacional.
- Redirecionamento automático para ServiceNow no momento correto da vez do usuário.



