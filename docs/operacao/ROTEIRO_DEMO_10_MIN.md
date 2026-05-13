# Roteiro de Demonstração - FilaPro (10 Minutos)

## Objetivo da demo

Demonstrar, em 10 minutos, como o FilaPro organiza o uso de recurso compartilhado com segurança, controle e rastreabilidade.

---

## Estrutura da apresentação (10 min)

1. Abertura e problema atual (1 min)
2. Visão da solução (1 min)
3. Fluxo do usuário comum (3 min)
4. Fluxo administrativo (3 min)
5. Segurança e validações (1 min)
6. Encerramento e próximos passos (1 min)

---

## Pré-demo (checklist rápido)

1. Backend iniciado
2. Frontend iniciado
3. Navegador com páginas acessíveis
4. Conta admin funcional
5. Um usuário de teste pronto ou criar ao vivo
6. Canal SSE e pop-up de notificacao in-app funcionando para a demo

---

## Script falado + ação em tela

## 1) Abertura - 1 min

Fala sugerida:

Hoje vamos mostrar como o FilaPro transforma um processo manual de compartilhamento em um fluxo controlado, com fila automática, autenticação individual e auditoria.

Ação:

- Mostrar rapidamente a visão geral do projeto e as duas entradas:
  - login admin
  - login de usuário

---

## 2) Visão da solução - 1 min

Fala sugerida:

A solução tem dois perfis. O usuário comum gerencia sua própria fila e histórico. O administrador gerencia a operação completa, auditoria e exportação de dados.

Ação:

- Mostrar as URLs de acesso
- Destacar que cada perfil possui permissões distintas

---

## 3) Fluxo do usuário comum - 3 min

### Etapa A: Cadastro/Login

Fala sugerida:

Cada colaborador possui login individual, garantindo rastreabilidade por pessoa.

Ação:

1. Abrir página de usuário
2. Fazer cadastro rápido (ou login)
3. Mostrar redirecionamento para painel pessoal

### Etapa B: Entrada na fila

Fala sugerida:

Com sessão autenticada, o usuário entra na fila com um clique e passa a acompanhar sua posição em tempo real.

Ação:

1. Clicar em entrar na fila
2. Mostrar posição retornada
3. Atualizar posição manualmente

### Etapa C: Saída e histórico

Fala sugerida:

O usuário pode encerrar a sessão quando estiver em 1o lugar, ou sair da fila quando estiver em 2o lugar ou abaixo, sempre mantendo a fila organizada.

Ação:

1. Mostrar botão dinâmico da fila ("Encerrar Sessão" no 1o, "Sair da Fila" no 2o+)
2. Clicar no botão correspondente ao cenário
3. Exibir fila reordenada e seção de histórico

---

## 4) Fluxo do administrador - 3 min

### Etapa A: Login admin

Fala sugerida:

O perfil administrativo concentra o controle operacional e a governança.

Ação:

1. Abrir login admin
2. Entrar no painel principal

### Etapa B: Operação da fila

Fala sugerida:

O admin visualiza a fila global, chama a próxima pessoa e remove itens quando necessário.

Ação:

1. Mostrar lista da fila
2. Chamar próximo usuário
3. Mostrar atualização de estado

### Etapa C: Governança

Fala sugerida:

Além da operação, temos histórico global, auditoria e integração com Excel para controle e prestação de contas.

Ação:

1. Mostrar histórico global
2. Mostrar opção de exportação Excel
3. Mostrar ponto de auditoria

---

## 5) Segurança e validações - 1 min

Fala sugerida:

O sistema foi endurecido para ambiente interno corporativo. Aplicamos sessão por cookie HttpOnly, senha forte, rate limit, CORS restrito e proteção de endpoints sensíveis.

Ação:

- Mostrar rapidamente o documento técnico de execução e validação
- Destacar que os testes metodológicos foram concluídos

---

## 6) Encerramento - 1 min

Fala sugerida:

Com o FilaPro, saímos de um processo manual para um fluxo padronizado, seguro e auditável. O sistema já está apto para servidor interno, com plano claro de evolução.

Ação:

- Encerrar com próximos passos:
  1. homologação final com time piloto
  2. publicação interna
  3. acompanhamento de métricas na primeira semana

---

## Dicas para apresentação

1. Evitar navegar em telas não planejadas
2. Ter usuário de teste pronto para não perder tempo
3. Deixar backend e frontend já iniciados antes da reunião
4. Usar relógio para manter os 10 minutos
5. Encerrar sempre com valor de negócio e próximos passos
