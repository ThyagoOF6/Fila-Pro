# 🚀 Scripts de Inicialização - FilaPro

Um arquivo `.bat` para iniciar o sistema de forma fácil no Windows.

---

## 📋 Opção Disponível

### 1️⃣ **iniciar-tudo.bat**

**O que faz:**
- ✅ Verifica se Python está instalado
- ✅ Verifica dependências
- ✅ Abre Backend em uma janela
- ✅ Abre Frontend em outra janela
- ✅ Aguarda 3 segundos para sincronizar

**Como usar:**
```bash
Clique 2x em: iniciar-tudo.bat
```

**Resultado:**
- Duas janelas do terminal abrem
- Backend: `http://localhost:5000`
- Frontend: `http://localhost:8000`
- Sistema pronto em segundos

**Melhor para:** Uso diário e primeira execução

---

## 🎯 Passo a Passo

### Primeira Vez

1. **Abra PowerShell ou CMD**
   - Clique direito na pasta
   - Selecione "Abrir terminal aqui"

2. **Instale dependências**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Execute o script**
   ```bash
   iniciar-tudo.bat
   ```

### Uso Futuro (Diário)

Simplesmente clique 2x em: **`iniciar-tudo.bat`**

---

## 🖥️ O que Acontece

Quando você executa qualquer script:

```
1. Terminal 1 abre (Backend)
   └─ Mostra: "Running on http://127.0.0.1:5000"
   
2. Terminal 2 abre (Frontend)
   └─ Mostra: "Serving HTTP on 0.0.0.0 port 8000"
   
3. Acesse: http://localhost:8000
   └─ Sistema abre no navegador padrão
```

---

## ⚙️ Configuração Personalizada

### Mudar Portas

Edite os scripts `.bat` e procure por:

**Backend (padrão 5000):**
```bat
cd backend && python app.py
```

**Frontend (padrão 8000):**
```bat
cd frontend && python -m http.server 8000
```

Mude o número `8000` para a porta desejada.

---

## 🛑 Como Parar

### Opção 1: Fechar Janelas
```
Alt + F4 em cada janela
```

### Opção 2: Ctrl+C
```
Clique em cada janela e pressione: Ctrl + C
```

---

## ❌ Troubleshooting

### "Python não encontrado"
```
1. Instale Python: https://www.python.org/
2. Reinicie o computador
3. Tente novamente
```

### "Erro ao instalar dependências"
```
1. Abra PowerShell como Administrador
2. Execute: pip install -r backend\requirements.txt
3. Tente novamente
```

### "Porta já em uso"
```
1. Encerre outro processo usando a porta:
   - Tarefa do Windows Ctrl+Shift+Esc
   - Procure por "python"
   - Encerre-o
   
2. Ou mude a porta nos scripts
```

### "Fila corrompida"
```
1. Resetar banco Oracle (verificar com DBA)
2. Reiniciar o sistema
```

---

## 📊 Status

### Backend Rodando?
```
Acesse: http://localhost:5000/api/health

Resposta esperada:
{"status": "OK", "timestamp": "..."}
```

### Frontend Rodando?
```
Acesse: http://localhost:8000

Você deve ver a página de login
```

---

## 💡 Dicas

### 1. Criar Atalho na Área de Trabalho

```
1. Clique direito em "iniciar-tudo.bat"
2. Selecione "Enviar para" > "Área de Trabalho"
3. Pronto! Atalho criado
```

### 2. Adicionar ao Menu Iniciar

```
1. Clique direito em "iniciar-tudo.bat"
2. Selecione "Fixar ao Iniciar"
3. Aparecerá no Menu Iniciar do Windows
```

### 3. Executar ao Iniciar o Windows

```
1. Pressione: Win + R
2. Digite: shell:startup
3. Copie "iniciar-tudo.bat" para essa pasta
4. Próxima vez que ligar o PC, rodará automaticamente
```

---

## 🔍 Ver Logs

### Backend Log
```
A janela do terminal mostra todos os erros e requisições
```

### Frontend Log
```
Abra o navegador
Pressione: F12
Vá em: Console
Veja os logs e erros
```

---

## 📝 Arquivo de Configuração

Se precisar customizar, edite: `backend/.env`

```env
FLASK_ENV=development
ORACLE_HOST=...
ORACLE_PORT=...
SECRET_KEY=...
SSO_CLIENT_ID=...
```

---

## ✅ Checklist de Uso

- [ ] Python instalado?
- [ ] Dependências instaladas?
- [ ] Scripts de inicialização criados?
- [ ] Backend rodando?
- [ ] Frontend rodando?
- [ ] Pode acessar http://localhost:8000?
- [ ] Login funciona?

---

**Tudo pronto! Aproveite! 🚀**
