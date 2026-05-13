import jwt
import sqlite3
import os
import secrets
import time
from pathlib import Path
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import request, jsonify, g
import json

DB_PATH = str(Path(__file__).resolve().parent / 'filapro.db')

SECRET_KEY = os.getenv('SECRET_KEY')
TOKEN_EXPIRATION_HOURS = 24
REMEMBER_ME_TOKEN_EXPIRATION_HOURS = int(os.getenv('REMEMBER_ME_TOKEN_EXPIRATION_HOURS', '720'))

if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY não configurada. Defina SECRET_KEY no ambiente antes de iniciar.')

APP_ENV = os.getenv('APP_ENV', 'development').lower()
COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
COOKIE_SAMESITE = os.getenv('COOKIE_SAMESITE', 'Lax')

MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', '5'))
LOGIN_ATTEMPT_WINDOW_SECONDS = int(os.getenv('LOGIN_ATTEMPT_WINDOW_SECONDS', '900'))
LOGIN_LOCK_SECONDS = int(os.getenv('LOGIN_LOCK_SECONDS', '900'))
_LOGIN_ATTEMPTS = {}

def validar_senha_forte(senha):
    """Valida política de senha forte para ambientes corporativos."""
    if len(senha) < 10:
        return False
    tem_maiuscula = any(c.isupper() for c in senha)
    tem_minuscula = any(c.islower() for c in senha)
    tem_numero = any(c.isdigit() for c in senha)
    especiais = '!@#$%^&*()-_=+[]{};:,.?/|\\'
    tem_especial = any(c in especiais for c in senha)
    return tem_maiuscula and tem_minuscula and tem_numero and tem_especial

def _checar_bloqueio_login(chave):
    agora = time.time()
    dados = _LOGIN_ATTEMPTS.get(chave)
    if not dados:
        return False

    if dados.get('blocked_until', 0) > agora:
        return True

    if agora - dados.get('first', agora) > LOGIN_ATTEMPT_WINDOW_SECONDS:
        _LOGIN_ATTEMPTS.pop(chave, None)
        return False

    return False

def _registrar_falha_login(chave):
    agora = time.time()
    dados = _LOGIN_ATTEMPTS.get(chave)

    if not dados or (agora - dados.get('first', agora) > LOGIN_ATTEMPT_WINDOW_SECONDS):
        _LOGIN_ATTEMPTS[chave] = {'count': 1, 'first': agora, 'blocked_until': 0}
        return

    dados['count'] += 1
    if dados['count'] >= MAX_LOGIN_ATTEMPTS:
        dados['blocked_until'] = agora + LOGIN_LOCK_SECONDS
    _LOGIN_ATTEMPTS[chave] = dados

def _limpar_falhas_login(chave):
    _LOGIN_ATTEMPTS.pop(chave, None)

def _obter_token_requisicao(nome_cookie):
    token = None
    if 'Authorization' in request.headers:
        auth_header = request.headers['Authorization']
        try:
            token = auth_header.split(' ')[1]
        except IndexError:
            return None

    if not token:
        token = request.cookies.get(nome_cookie)

    return token

def init_auth_db():
    """Inicializa tabelas de autenticação no SQLite."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Tabela de admins
        cursor.execute('''CREATE TABLE IF NOT EXISTS admin_users (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         username TEXT UNIQUE NOT NULL,
                         password_hash TEXT NOT NULL,
                         role TEXT DEFAULT 'admin',
                         ativo INTEGER DEFAULT 1,
                         criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                         ultimo_acesso TIMESTAMP)''')

        # Tabela de tokens
        cursor.execute('''CREATE TABLE IF NOT EXISTS auth_tokens (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         admin_id INTEGER NOT NULL,
                         token TEXT UNIQUE NOT NULL,
                         criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                         expira_em TIMESTAMP,
                         FOREIGN KEY(admin_id) REFERENCES admin_users(id))''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_auth_tokens_token ON auth_tokens(token)')
        
        conn.commit()
        cursor.close()
        conn.close()
        print('[OK] Tabelas de autenticacao criadas no SQLite')
    except sqlite3.Error:
        raise

def criar_admin_padrao():
    """Cria admin padrão na primeira execução"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Verificar se já existe admin
        cursor.execute('SELECT COUNT(*) FROM admin_users')
        count = cursor.fetchone()[0]
        
        if count == 0:
            username = os.getenv('ADMIN_INITIAL_USERNAME', 'admin')
            password = os.getenv('ADMIN_INITIAL_PASSWORD')

            if not password:
                if APP_ENV == 'production':
                    cursor.close()
                    conn.close()
                    raise RuntimeError(
                        'ADMIN_INITIAL_PASSWORD é obrigatório em produção quando não há admin criado.'
                    )
                # Evita senha padrão hardcoded em ambiente de desenvolvimento.
                password = secrets.token_urlsafe(18) + 'Aa1!'
                print('⚠️ ADMIN_INITIAL_PASSWORD não definida. Senha temporária gerada para o admin inicial.')

            if not validar_senha_forte(password):
                cursor.close()
                conn.close()
                raise RuntimeError(
                    'ADMIN_INITIAL_PASSWORD não atende política de senha forte (10+ chars, maiúscula, minúscula, número e especial).'
                )
            
            password_hash = generate_password_hash(password)
            
            cursor.execute('''INSERT INTO admin_users (username, password_hash, role) 
                             VALUES (:username, :password_hash, :role)''',
                         {'username': username, 'password_hash': password_hash, 'role': 'admin'})
            
            conn.commit()
            print('[OK] Admin inicial criado com sucesso.')
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f'Erro ao criar admin padrão: {e}')

def gerar_token(admin_id, expiration_hours=TOKEN_EXPIRATION_HOURS, remember_me=False):
    """Gera JWT token"""
    if remember_me:
        expiration_hours = REMEMBER_ME_TOKEN_EXPIRATION_HOURS
    
    payload = {
        'admin_id': admin_id,
        'exp': datetime.utcnow() + timedelta(hours=expiration_hours),
        'iat': datetime.utcnow()
    }
    
    token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')
    
    # Salvar token no banco
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''INSERT INTO auth_tokens (admin_id, token, expira_em) 
                     VALUES (:admin_id, :token, :expira_em)''',
                 {'admin_id': admin_id, 'token': token, 'expira_em': payload['exp']})
    
    # Atualizar último acesso
    cursor.execute('UPDATE admin_users SET ultimo_acesso = CURRENT_TIMESTAMP WHERE id = :id',
                  {'id': admin_id})
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return token

def verificar_token(token):
    """Verifica e decodifica JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def autenticacao_requerida(f):
    """Decorator para proteger endpoints"""
    @wraps(f)
    def decorador(*args, **kwargs):
        token = _obter_token_requisicao('auth_token')
        
        if not token:
            return jsonify({'erro': 'Token não fornecido'}), 401
        
        # Verificar token
        payload = verificar_token(token)
        if not payload:
            return jsonify({'erro': 'Token inválido ou expirado'}), 401
        
        # Verificar se token existe no banco
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''SELECT admin_id FROM auth_tokens 
                         WHERE token = :token AND expira_em > datetime('now')''',
                     {'token': token})
        
        resultado = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not resultado:
            return jsonify({'erro': 'Token revogado'}), 401
        
        # Armazenar admin_id no contexto
        g.admin_id = payload['admin_id']
        
        return f(*args, **kwargs)
    
    return decorador

def obter_admin_atual():
    """Obtém o admin atualmente autenticado"""
    if not hasattr(g, 'admin_id'):
        return None
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''SELECT id, username, role FROM admin_users WHERE id = :id''',
                  {'id': g.admin_id})

    resultado = cursor.fetchone()
    if resultado:
        admin = {
            'id': resultado[0],
            'username': resultado[1],
            'role': resultado[2]
        }
    else:
        admin = None
    
    cursor.close()
    conn.close()
    
    return admin

# ==================== ENDPOINTS DE AUTENTICAÇÃO ====================

def registrar_endpoints_auth(app):
    """Registra endpoints de autenticação na app"""
    
    @app.route('/api/auth/login', methods=['POST'])
    def login():
        """Login com username/password"""
        dados = request.json
        username = dados.get('username')
        password = dados.get('password')
        remember_me = bool(dados.get('remember_me', False))
        chave_rate_limit = f"{request.remote_addr}:{username or 'sem_usuario'}"

        if _checar_bloqueio_login(chave_rate_limit):
            return jsonify({'erro': 'Muitas tentativas. Tente novamente mais tarde.'}), 429
        
        if not username or not password:
            return jsonify({'erro': 'Username e password são obrigatórios'}), 400
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Procurar admin
        cursor.execute('SELECT id, password_hash, ativo FROM admin_users WHERE username = :username',
                      {'username': username})
        
        admin = cursor.fetchone()
        
        if not admin or not check_password_hash(admin[1], password):
            cursor.close()
            conn.close()
            _registrar_falha_login(chave_rate_limit)
            return jsonify({'erro': 'Credenciais inválidas'}), 401
        
        if not admin[2]:  # ativo = 0
            cursor.close()
            conn.close()
            _registrar_falha_login(chave_rate_limit)
            return jsonify({'erro': 'Usuário desativado'}), 403
        
        cursor.close()
        conn.close()
        _limpar_falhas_login(chave_rate_limit)
        
        # Gerar token
        token = gerar_token(admin[0], remember_me=remember_me)
        expiration_hours = REMEMBER_ME_TOKEN_EXPIRATION_HOURS if remember_me else TOKEN_EXPIRATION_HOURS
        
        resposta = jsonify({
            'mensagem': 'Login bem-sucedido',
            'token': token,
            'usuario': {
                'id': admin[0],
                'username': username
            }
        })
        resposta.set_cookie(
            'auth_token',
            token,
            max_age=expiration_hours * 3600,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite=COOKIE_SAMESITE,
            path='/api'
        )
        return resposta, 200
    
    @app.route('/api/auth/me', methods=['GET'])
    @autenticacao_requerida
    def obter_perfil():
        """Obtém perfil do admin autenticado"""
        admin = obter_admin_atual()
        
        if not admin:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        
        return jsonify(admin), 200
    
    @app.route('/api/auth/mudar-senha', methods=['POST'])
    @autenticacao_requerida
    def mudar_senha():
        """Muda senha do admin"""
        dados = request.json
        senha_atual = dados.get('senha_atual')
        senha_nova = dados.get('senha_nova')
        
        if not senha_atual or not senha_nova:
            return jsonify({'erro': 'Senhas são obrigatórias'}), 400
        
        if not validar_senha_forte(senha_nova):
            return jsonify({'erro': 'Senha fraca. Use 10+ caracteres com maiúscula, minúscula, número e símbolo.'}), 400
        
        admin_id = g.admin_id
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Verificar senha atual
        cursor.execute('SELECT password_hash FROM admin_users WHERE id = :id', {'id': admin_id})
        resultado = cursor.fetchone()
        
        if not resultado or not check_password_hash(resultado[0], senha_atual):
            cursor.close()
            conn.close()
            return jsonify({'erro': 'Senha atual incorreta'}), 401
        
        # Atualizar senha
        nova_hash = generate_password_hash(senha_nova)
        cursor.execute('UPDATE admin_users SET password_hash = :password_hash WHERE id = :id',
                      {'password_hash': nova_hash, 'id': admin_id})
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'mensagem': 'Senha alterada com sucesso'}), 200
    
    @app.route('/api/auth/logout', methods=['POST'])
    @autenticacao_requerida
    def logout():
        """Faz logout (revoga token)"""
        token = _obter_token_requisicao('auth_token')
        if not token:
            return jsonify({'erro': 'Token não fornecido'}), 401
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Deletar token
        cursor.execute('DELETE FROM auth_tokens WHERE token = :token', {'token': token})
        
        conn.commit()
        cursor.close()
        conn.close()
        
        resposta = jsonify({'mensagem': 'Logout bem-sucedido'})
        resposta.delete_cookie('auth_token', path='/api')
        return resposta, 200
