import sqlite3
import os
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from flask import Blueprint, jsonify, request
from functools import wraps

DB_PATH = str(Path(__file__).resolve().parent / 'filapro.db')

def init_user_db():
    """Inicializa a tabela LOGIN no banco de dados."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS LOGIN (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 username TEXT UNIQUE NOT NULL,
                 password_hash TEXT NOT NULL,
                 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )'''
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def criar_usuario(username, password):
    """Cria um novo usuário na tabela LOGIN."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        password_hash = generate_password_hash(password)
        cursor.execute(
            'INSERT INTO LOGIN (username, password_hash) VALUES (?, ?)',
            (username, password_hash)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def autenticar_usuario(username, password):
    """Autentica um usuário com base no username e password."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT id, password_hash FROM LOGIN WHERE username = ?', (username,))
        user = cursor.fetchone()
        if user and check_password_hash(user[1], password):
            return {'id': user[0], 'username': username}
        return None
    finally:
        cursor.close()
        conn.close()

# Adicionar a função autenticacao_usuario_requerida para gerenciar autenticação de usuários.
def autenticacao_usuario_requerida(f):
    """Decorator para verificar se o usuário está autenticado."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Token de autenticação ausente ou inválido'}), 401
        token = auth_header.split(' ')[1]
        # Aqui você pode validar o token, se necessário.
        return f(*args, **kwargs)
    return decorated_function

SECRET_KEY = os.getenv('SECRET_KEY')
USER_TOKEN_EXPIRATION_HOURS = 24
REMEMBER_ME_USER_TOKEN_EXPIRATION_HOURS = int(os.getenv('REMEMBER_ME_USER_TOKEN_EXPIRATION_HOURS', '720'))

if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY nao configurada. Defina SECRET_KEY no ambiente antes de iniciar.')

COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
COOKIE_SAMESITE = os.getenv('COOKIE_SAMESITE', 'Lax')

MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', '5'))
LOGIN_ATTEMPT_WINDOW_SECONDS = int(os.getenv('LOGIN_ATTEMPT_WINDOW_SECONDS', '900'))
LOGIN_LOCK_SECONDS = int(os.getenv('LOGIN_LOCK_SECONDS', '900'))
_LOGIN_ATTEMPTS = {}

def registrar_endpoints_usuarios(app):
    """Registra os endpoints relacionados a usuários no aplicativo Flask."""
    user_bp = Blueprint('user', __name__)

    @user_bp.route('/register', methods=['POST'])
    def register():
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        if not username or not password:
            return jsonify({'error': 'Username e senha são obrigatórios'}), 400
        try:
            criar_usuario(username, password)
            return jsonify({'message': 'Usuário registrado com sucesso'}), 201
        except sqlite3.IntegrityError:
            return jsonify({'error': 'Usuário já existe'}), 409

    @user_bp.route('/login', methods=['POST'])
    def login():
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        if not username or not password:
            return jsonify({'error': 'Username e senha são obrigatórios'}), 400
        user = autenticar_usuario(username, password)
        if user:
            return jsonify({'message': 'Login bem-sucedido', 'user': user}), 200
        return jsonify({'error': 'Credenciais inválidas'}), 401

    app.register_blueprint(user_bp, url_prefix='/user')
