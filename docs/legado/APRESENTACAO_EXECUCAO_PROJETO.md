# Apresentação Técnica - Execução do Projeto FilaPro

## 1. Objetivo do Projeto

O projeto FilaPro foi desenvolvido para gerenciar de forma profissional o compartilhamento de acesso a um recurso interno (app/sistema), com:

- fila de uso organizada (FIFO),
- autenticação individual por usuário,
- painel administrativo,
- histórico de uso,
- notificações in-app em tempo real (SSE),
- auditoria de ações,
- exportação/importação por Excel.

Este documento descreve como a solução é executada em ambiente corporativo interno, quais ferramentas são utilizadas, e como cada componente opera em produção.

---

## 2. Visão Geral da Arquitetura

A solução é composta por duas camadas principais:

1. Backend (API Flask)
2. Frontend (HTML/CSS/JavaScript)

Além disso, utiliza:

- Oracle para persistência,
- SSE para notificações em tempo real no app,
- JWT para sessão/autenticação,
- cookies HttpOnly para segurança de sessão,
- planilha Excel para integração operacional.

### Fluxo de alto nível

1. Usuário acessa interface web.
2. Usuário faz login (ou cadastro).
3. Backend valida credenciais e cria sessão segura.
4. Usuário entra na fila autenticada.
5. Sistema controla posição, histórico e notificações in-app.
6. Admin opera fila, auditoria e exportações.

---

## 3. Estrutura de Pastas e Arquivos Relevantes

```text
projeto-fila-vivonow/
├── backend/
│   ├── app.py
│   ├── auth_service.py
│   ├── jwt_middleware.py
│   ├── notification_hub.py
│   ├── queue_service.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── login.html (legacy)
│   ├── index.html
│   ├── script.js
│   └── styles.css
├── dados/
│   └── (artefatos Oracle)
├── docs/
│   ├── operacao/
│   ├── planejamento/
│   └── fase-implementacao/
└── scripts/testes/
```

---

## 4. Tecnologias e Ferramentas Utilizadas

## 4.1 Backend

- Python 3.x
- Flask (API)
- Flask-CORS (controle de CORS)
- PyJWT (token JWT)
- werkzeug.security (hash de senha)
- python-dotenv (variáveis de ambiente)
- openpyxl (Excel)
- oracledb (banco Oracle)

## 4.2 Frontend

- HTML5
- CSS3
- JavaScript (vanilla)
- Fetch API com `credentials: 'include'` para sessão por cookie

## 4.3 Integrações

- SSE (Server-Sent Events) para notificações em tempo real no frontend
- Sem dependência de provedor externo de mensagens

## 4.4 Operação e execução

- PowerShell/CMD (Windows)
- Python HTTP server para servir frontend
- Script de inicialização (`iniciar-tudo.bat`)

---

## 5. Modelo de Segurança Implementado

A versão atual foi endurecida para cenário corporativo interno.

## 5.1 Controles aplicados

1. Segredo obrigatório
- `SECRET_KEY` é obrigatório no ambiente.
- Sem `SECRET_KEY`, o backend não inicializa.

2. Sessão segura por cookie HttpOnly
- Login cria cookie de sessão (`auth_token` / `user_token`).
- Cookies com `HttpOnly` e parâmetros de segurança (`SameSite`, `Secure`).
- Evita exposição direta do token em `localStorage`.

3. Senha forte obrigatória
- Política de senha forte em cadastro e troca de senha.
- Critérios: tamanho mínimo + maiúscula + minúscula + número + símbolo.

4. Proteção contra brute force
- Rate limit em tentativas de login.
- Após múltiplas falhas, responde com `429` temporariamente.

5. CORS restrito
- Origens permitidas definidas por variável (`ALLOWED_ORIGINS`).
- Não há mais CORS aberto indiscriminadamente.

6. Endpoints sensíveis protegidos
- Leitura de fila e histórico geral agora requer autenticação admin.

7. Eventos de notificação em tempo real
- Eventos de fila são publicados no canal SSE e consumidos pelo frontend.

8. Execução sem debug por padrão
- `FLASK_DEBUG=false` em ambiente de execução interno/produtivo.

---

## 6. Como Funciona a Autenticação

## 6.1 Perfis

- Admin: gerencia fila global, histórico global, auditoria e Excel.
- Usuário comum: gerencia apenas sua própria sessão/fila/histórico.

## 6.2 Fluxo de login (usuário/admin)

1. Frontend envia credenciais para API.
2. Backend valida credenciais no banco.
3. Backend gera JWT e grava token em tabela de tokens.
4. Backend retorna cookie HttpOnly de sessão.
5. Frontend usa `credentials: 'include'` nas chamadas protegidas.

## 6.3 Logout

1. Frontend chama endpoint de logout.
2. Backend revoga token no banco.
3. Backend remove cookie de sessão.

---

## 7. Banco de Dados e Persistência

O banco Oracle contém as principais entidades:

- `admin_users`: contas administrativas
- `auth_tokens`: sessões/token de admin
- `users`: contas de usuários comuns
- `user_tokens`: sessões/token de usuário
- `usuarios`: entidade operacional para fila/histórico
- `fila`: fila atual de uso
- `historico`: histórico consolidado de uso
- `audit_logs`: trilha de auditoria administrativa

### Observação de operação

O sistema utiliza vinculação entre `users` e `usuarios` para manter compatibilidade e rastreabilidade no fluxo de fila.

---

## 8. Fluxo Funcional da Fila (Operação)

## 8.1 Usuário comum

1. Usuário faz login.
2. Acessa painel pessoal.
3. Clica em "Entrar na Fila".
4. Sistema calcula posição e grava na fila.
5. Usuário acompanha posição em tempo real.
6. Usuário sai da fila quando necessário.
7. Histórico pessoal fica disponível.

## 8.2 Administrador

1. Admin faz login em painel administrativo.
2. Visualiza fila global.
3. Chama próxima pessoa (`/fila/proxima`).
4. Remove itens de fila quando necessário.
5. Exporta/importa dados Excel.
6. Consulta auditoria e relatórios.

---

## 9. Notificações In-App (SSE)

## 9.1 Produção

Com o dashboard aberto e autenticado:

- eventos de fila são enviados em tempo real para o frontend,
- popup de notificação é exibido ao usuário,
- som de sino pode ser ativado pelo botão "Ativar som".

## 9.2 Operação

Sem dependências externas de mensageria:

- sistema continua funcional sem custo por mensagem,
- comunicação de evento ocorre entre backend e frontend via SSE.

---

## 10. Excel e Integração Operacional

O módulo Excel permite:

- exportar dados da fila/histórico,
- importar dados para apoio operacional,
- facilitar auditoria e apresentação de resultados.

Biblioteca utilizada: `openpyxl`.

---

## 11. Execução no Servidor Interno (Passo a Passo)

## 11.1 Pré-requisitos

- Python 3.x instalado
- portas internas liberadas conforme política (ex.: 5000 API, 8000 frontend)
- variáveis de ambiente definidas

## 11.2 Instalação de dependências

```bash
cd backend
pip install -r requirements.txt
```

## 11.3 Configuração de ambiente

1. Copiar `backend/.env.example` para `backend/.env`
2. Ajustar valores reais:

```env
APP_ENV=production
APP_HOST=127.0.0.1
APP_PORT=5000
FLASK_DEBUG=false

SECRET_KEY=<chave-forte>
ALLOWED_ORIGINS=http://seu-frontend-interno
COOKIE_SECURE=true
COOKIE_SAMESITE=Lax

ADMIN_INITIAL_USERNAME=admin
ADMIN_INITIAL_EMAIL=admin@empresa.local
ADMIN_INITIAL_PASSWORD=<senha-forte>

MAX_LOGIN_ATTEMPTS=5
LOGIN_ATTEMPT_WINDOW_SECONDS=900
LOGIN_LOCK_SECONDS=900

# Notificações in-app (SSE)
# Nenhuma credencial externa obrigatória
```

## 11.4 Subir backend

```bash
cd backend
python app.py
```

## 11.5 Subir frontend

```bash
cd frontend
python -m http.server 8000
```

## 11.6 Acessos

- Admin login: `http://<host-frontend>:8000/login.html`
- Usuário login: `http://<host-frontend>:8000/user_login.html`

---

## 12. Validação Metódica (Checklist de Go-Live)

Executar e registrar evidências para cada item:

1. API sem auth em endpoint protegido retorna 401
2. Login admin retorna cookie HttpOnly
3. Endpoint protegido com sessão admin retorna 200
4. Cadastro com senha fraca retorna 400
5. Cadastro com senha forte retorna 201
6. Rate limit dispara 429 após tentativas inválidas repetidas
7. CORS aceita apenas origem autorizada
8. `quick_test.py` com sucesso
9. Backend sem debug ativo
10. Não há segredo hardcoded em produção

---

## 13. Riscos Operacionais e Mitigações

## 13.1 Riscos residuais

1. SQLite em ambiente de alto volume concorrente
- mitigação: migrar para PostgreSQL/MySQL em escala maior.

2. Deploy sem HTTPS interno
- mitigação: proxy reverso com TLS interno (Nginx/IIS).

3. Cliente desconectado do frontend
- mitigação: reconexão automática do EventSource e atualização manual da fila.

4. Gestão manual de ambiente
- mitigação: padronizar variáveis por ambiente e CI/CD interno.

## 13.2 Recomendações de próxima fase

- Migrar backend para execução com Gunicorn/Waitress + reverse proxy.
- Centralizar logs em stack corporativa (ELK/Splunk/Azure Monitor).
- Adicionar testes automatizados de segurança no pipeline.
- Implementar backup automático do banco.

---

## 14. Ferramentas de Apresentação (para reunião)

Para apresentação executiva/técnica, recomenda-se:

1. Demonstração ao vivo
- Login admin
- Cadastro/login usuário
- Entrada e saída da fila
- Histórico e auditoria

2. Evidência técnica
- prints dos testes A-G
- resultado do `quick_test.py`
- trecho do `.env` (sem segredos reais)

3. Roteiro de fala
- problema original
- solução proposta
- segurança aplicada
- validação metódica
- plano de evolução

---

## 15. Resumo Executivo

O projeto FilaPro está pronto para operação em servidor interno com controles essenciais de segurança implementados:

- autenticação robusta,
- sessão segura por cookie HttpOnly,
- CORS restrito,
- política de senha forte,
- proteção contra brute force,
- auditoria e rastreabilidade,
- validação metódica de execução.

A solução atende o cenário de uso interno corporativo e já possui base técnica para evolução de escala e governança.

---

## 16. Anexo - Comandos Úteis

### Subir backend

```bash
cd backend
python app.py
```

### Subir frontend

```bash
cd frontend
python -m http.server 8000
```

### Rodar validação rápida

```bash
cd backend
python scripts/testes/quick_test.py
```

### Verificar processos backend

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -like "*backend/app.py*" } |
  Select-Object ProcessId, CommandLine
```

### Encerrar backend

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -like "*backend/app.py*" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```


