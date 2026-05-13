# ✅ Checklist de Validação - Sistema Completo

Use este documento para verificar se tudo está funcionando corretamente.

---

## 🚀 Fase 1: Iniciação do Sistema

- [ ] Backend iniciado (`python app.py`)
  - Esperado: "Running on http://127.0.0.1:5000"
  - Sem erros de import
  - Banco de dados criado

- [ ] Frontend iniciado (`python -m http.server 8000`)
  - Esperado: "Serving HTTP on 0.0.0.0 port 8000"
  - Sem erros

- [ ] Ambos rodando simultaneamente em terminais diferentes

---

## 🔧 Fase 2: Banco de Dados (SQLite)

- [ ] Conexão SQLite está configurada em `.env`
  - DB_HOST, DB_PORT, DB_SERVICE, DB_USER, DB_PASSWORD

- [ ] Tabelas foram criadas automaticamente no startup
  - [ ] fila_usuarios
  - [ ] fila
  - [ ] historico

Para verificar via SQL:
```sql
SELECT table_name FROM user_tables WHERE table_name IN ('FILA_USUARIOS','FILA','HISTORICO');
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
print(c.fetchall())
```

---

## 👤 Fase 3: Interface de Usuário (Novo)

### 3.1 - Acessar Tela de Login de Usuário

- [ ] Acesse: http://localhost:8000/user_login.html
  - Esperado: Página carrega sem erros
  - Ver 2 abas: "Entrar" e "Cadastro"
  - Styling correto (gradiente roxo)

### 3.2 - Criar Conta (Cadastro)

- [ ] Clique na aba "Cadastro"
  - [ ] Ver 4 campos:
    - [ ] Usuário
    - [ ] Email
    - [ ] Senha
    - [ ] Confirme a Senha
  - [ ] Botão "Criar Conta" está habilitado

- [ ] Preencha com dados válidos:
  - Usuário: `test_user_1`
  - Email: `usuario_teste@example.com`
  - Senha: `<senha_forte_teste>`
  - Confirme: `<senha_forte_teste>`

- [ ] Clique em "Criar Conta"
  - [ ] Ver mensagem: "Conta criada com sucesso! Redirecionando..."
  - [ ] Esperado: Redirecionar para user_dashboard.html em ~1s

- [ ] Se houver erro, anote:
  - [ ] Mensagem de erro específica
  - [ ] Verificar console do navegador (F12 → Console)

### 3.3 - Fazer Login

- [ ] Na tela de login, clique em "Entrar"
  - [ ] Ver 2 campos:
    - [ ] Email ou Usuário
    - [ ] Senha

- [ ] Use os dados do registro anterior:
  - Email/Usuário: `usuario_teste@example.com` (ou `test_user_1`)
  - Senha: `<senha_forte_teste>`

- [ ] Clique em "Entrar"
  - [ ] Ver mensagem: "Login realizado! Redirecionando..."
  - [ ] Esperado: Redirecionar para user_dashboard.html

- [ ] Se houver erro:
  - [ ] Anote mensagem de erro
  - [ ] Verifique se o backend está rodando
  - [ ] Verifique console (F12 → Console)

---

## 📊 Fase 4: Dashboard do Usuário

Após login bem-sucedido em user_dashboard.html:

### 4.1 - Header

- [ ] Seu nome aparece no canto direito
  - Formato: `👤 test_user_1` (ou nome do usuário)

- [ ] Botão "Sair" está visível
  - Cor vermelha
  - Clicável

### 4.2 - Fila Atual (Status e Posição)

- [ ] Card "Fila Atual" aparece
  - [ ] Sem erros de JavaScript
  - [ ] Lista de usuários renderizada

- [ ] Regras de status visual da fila
  - [ ] 1o item da fila mostra badge "🎯 USANDO APLICATIVO"
  - [ ] A partir do 2o item mostra badge "⏳ AGUARDANDO"
  - [ ] Posições aparecem corretamente (1, 2, 3...)

### 4.3 - Botões de Controle

- [ ] Botão "➕ Entrar na Fila" está clicável
  - [ ] Quando clicado → Esperar resposta
  - [ ] Mensagem de sucesso: "Você foi adicionado à fila"
  - [ ] Posição é atualizada (ex: "#1")

- [ ] Botão dinâmico de fila (na aba "Fila Atual")
  - [ ] Se usuário está em 1o lugar: botão "✅ Encerrar Sessão e Passar para Próximo"
  - [ ] Se usuário está em 2o lugar ou abaixo: botão "🚪 Sair da Fila"
  - [ ] Se usuário não está na fila: botão oculto
  - [ ] Clique em "Encerrar Sessão" remove o usuário e chama o próximo
  - [ ] Clique em "Sair da Fila" remove apenas o usuário atual e reordena posições

- [ ] Botão "🔄 Atualizar" está clicável
  - [ ] Quando clicado → Faz requisição imediata
  - [ ] Posição é atualizada

### 4.4 - Histórico de Uso

- [ ] Card "Histórico de Uso" aparece
  - [ ] Se nunca usou: "Você ainda não usou o sistema"
  - [ ] Se usou antes:
    - [ ] Tabela com colunas:
      - [ ] Data de Início
      - [ ] Data de Fim
      - [ ] Duração
    - [ ] Mostra cada sessão
    - [ ] Total de usos

### 4.5 - Atualização Automática

- [ ] Abra console (F12 → Console)
- [ ] Espere 30-40 segundos
- [ ] Verifique que posição foi atualizada automaticamente
  - [ ] Sem necessidade de clicar em nada

---

## 👨‍💼 Fase 5: Interface Admin (Mantida)

### 5.1 - Acessar Admin

- [ ] Acesse: http://localhost:8000/login.html
  - Esperado: Página de login do admin

- [ ] Preencha:
  - Usuario: `admin`
  - Senha: `<senha_admin_configurada>`

- [ ] Clique "Entrar"
  - [ ] Redireciona para index.html (painel admin)

### 5.2 - Admin Dashboard

- [ ] Ver abas:
  - [ ] Fila
  - [ ] Histórico
  - [ ] Usuários
  - [ ] Excel
  - [ ] Admin

- [ ] Funcionalidades mantidas:
  - [ ] Ver fila completa
  - [ ] Chamar próxima pessoa
  - [ ] Remover da fila
  - [ ] Exportar Excel
  - [ ] Ver auditoria

---

## 🧪 Fase 6: Testes Automáticos

### 6.1 - Preparar Ambiente

- [ ] Abra terminal na raiz do projeto
- [ ] Backend está rodando em outra janela

### 6.2 - Executar Testes

```bash
python scripts/testes/quick_test.py
```

- [ ] Teste 1: Registrar Novo Usuário ✅
  - [ ] Status Code 201
  - [ ] Retorna token
  - [ ] Retorna usuario com id

- [ ] Teste 2: Login de Usuário ✅
  - [ ] Status Code 200
  - [ ] Retorna token novo
  - [ ] Credenciais válidas

- [ ] Teste 3: Obter Perfil ✅
  - [ ] Status Code 200
  - [ ] Retorna dados do usuário

- [ ] Teste 4: Posição na Fila ✅
  - [ ] Status Code 200
  - [ ] Retorna na_fila (true/false)

- [ ] Teste 5: Histórico ✅
  - [ ] Status Code 200
  - [ ] Retorna total_usos
  - [ ] Retorna lista de historico

- [ ] Resumo Final:
  - [ ] Total de testes: 5
  - [ ] Testes Passados: 5
  - [ ] Taxa de Sucesso: 100%

---

## 🔐 Fase 7: Segurança

### 7.1 - Validações de Senha

- [ ] Tente registrar com senha < 6 caracteres
  - [ ] Erro: "Senha deve ter pelo menos 6 caracteres"

- [ ] Tente usar email duplicado
  - [ ] Erro: "Email já existe"

- [ ] Tente usar username duplicado
  - [ ] Erro: "Usuário ou email já existe"

### 7.2 - Token Security

- [ ] Fazer login → Token salvo em localStorage
  - [ ] Abra DevTools (F12 → Application)
  - [ ] Storage → localStorage
  - [ ] Ver `user_token` (começa com `eyJ`)
  - [ ] Ver `usuario` (JSON com dados)

- [ ] Logout → Token removido
  - [ ] Clique "Sair"
  - [ ] localStorage agora vazio

### 7.3 - Isolamento de Dados

- [ ] Registre 2 contas diferentes
  - [ ] Usuário 1: test_user_1
  - [ ] Usuário 2: test_user_2

- [ ] Login como Usuário 1
  - [ ] Ver nome do Usuário 1
  - [ ] Histórico do Usuário 1 vazio

- [ ] Logout → Login como Usuário 2
  - [ ] Ver nome do Usuário 2
  - [ ] Histórico do Usuário 2 vazio

- [ ] Confirmado: Dados isolados por usuário ✅

---

## 🔔 Fase 8: Notificações In-App (SSE)

- [ ] Ao abrir dashboard, canal SSE conecta sem erro?
- [ ] Ao chamar próxima pessoa, aparece pop-up de notificação?
- [ ] Som de sino toca após clicar em "Ativar som"?
- [ ] Reconexão automática ocorre ao recarregar página?

---

## 📊 Fase 9: Endpoints da API

Use Postman ou curl para validar endpoints:

### Registrar Usuário
```bash
curl -X POST http://localhost:5000/api/users/registrar \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"senha123"}'
```
- [ ] Esperado: 201 + token + usuario

### Login
```bash
curl -X POST http://localhost:5000/api/users/login \
  -H "Content-Type: application/json" \
  -d '{"email_ou_user":"test@example.com","password":"senha123"}'
```
- [ ] Esperado: 200 + token

### Obter Perfil (Requer Token)
```bash
curl -X GET http://localhost:5000/api/users/me \
  -H "Authorization: Bearer TOKEN_AQUI"
```
- [ ] Esperado: 200 + dados do usuário

---

## 🎯 Checklist Final

- [ ] Todas as fases completadas (1-9)
- [ ] Sem erros no console do navegador
- [ ] Sem erros no terminal Python
- [ ] Banco de dados funcional
- [ ] Login/Logout funcionando
- [ ] Fila funcional
- [ ] Histórico salvando
- [ ] Admin mantendo funcionalidades
- [ ] Documentação lida e entendida

---

## ⚠️ Possíveis Problemas

| Problema | Solução |
|----------|---------|
| "Erro de conexão" | Verifique se backend está rodando |
| "Erro 404" | Verifique URLs (porta 5000 vs 8000) |
| "Senha incorreta" | Verifique maiúscula/minúscula |
| "Token expirado" | Faça logout/login novamente |
| "Email já existe" | Use email único na hora do teste |
| "Notificação não aparece" | Verifique conexão SSE em `/api/notificacoes/stream` |
| "Sem histórico" | Histórico cria após primeira sessão |

---

## 📞 Suporte

Se encontrar problemas:

1. **Verificar logs**
   - Terminal backend (erros Python)
   - Console navegador (F12 → Console)
   - Network tab (F12 → Network) para requests

2. **Verificar documentação**
   - README.md
   - docs/operacao/GUIA_FUNCIONAMENTO_APLICATIVO.md
   - RESUMO_IMPLEMENTACAO.md

3. **Resetar**
   - Resetar banco Oracle (deletar schemas de teste)
   - Reiniciar backend
   - Limpar localStorage do navegador

---

## ✅ Sucesso!

Se todos os itens foram marcados ✅, o sistema está **100% funcional** e pronto para uso!

**Data de Validação**: ________________
**Testado Por**: _____________________
**Status**: [ ] Aprovado [ ] Melhorias Necessárias

---

**Versão**: 1.0
**Data**: 2024
**Sistema**: FilaPro - Gerenciador de Fila

