"""
Serviço de autenticação com integração SSO
Refatorado para usar sso_service + jwt_provider
"""
import os
import time
from functools import wraps
from flask import request, jsonify, g
from config import (
    APP_ENV,
    COOKIE_SECURE,
    COOKIE_SAMESITE,
    ENABLE_JWT_DEBUG
)
from sso_service import sso_service
from jwt_provider import jwt_provider
from exceptions import (
    InvalidCredentialsException,
    SsoException,
    SsoTimeoutException,
    UnauthorizedException
)

# Rate limiting em memória
_LOGIN_ATTEMPTS = {}
MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', '5'))
LOGIN_ATTEMPT_WINDOW_SECONDS = int(os.getenv('LOGIN_ATTEMPT_WINDOW_SECONDS', '900'))
LOGIN_LOCK_SECONDS = int(os.getenv('LOGIN_LOCK_SECONDS', '900'))

# Tokens
TOKEN_EXPIRATION_HOURS = 24
REMEMBER_ME_TOKEN_EXPIRATION_HOURS = int(os.getenv('REMEMBER_ME_TOKEN_EXPIRATION_HOURS', '720'))


# ==================== RATE LIMITING ====================

def _checar_bloqueio_login(chave: str) -> bool:
    """Verifica se login está bloqueado por rate limit"""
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


def _registrar_falha_login(chave: str):
    """Registra tentativa falhada de login"""
    agora = time.time()
    dados = _LOGIN_ATTEMPTS.get(chave)

    if not dados or (agora - dados.get('first', agora) > LOGIN_ATTEMPT_WINDOW_SECONDS):
        _LOGIN_ATTEMPTS[chave] = {'count': 1, 'first': agora, 'blocked_until': 0}
        return

    dados['count'] += 1
    if dados['count'] >= MAX_LOGIN_ATTEMPTS:
        dados['blocked_until'] = agora + LOGIN_LOCK_SECONDS
    _LOGIN_ATTEMPTS[chave] = dados


def _limpar_falhas_login(chave: str):
    """Limpa registro de falhas após sucesso"""
    _LOGIN_ATTEMPTS.pop(chave, None)


# ==================== AUTENTICAÇÃO COM SSO ====================

def autenticar_com_sso(username: str, password: str, system: str = None) -> dict:
    """
    Autentica usuário via SSO externo

    Args:
        username: Nome do usuário
        password: Senha do usuário
        system: Sistema (opcional)

    Returns:
        Dicionário com os dados relevantes da autenticação

    Raises:
        InvalidCredentialsException: Credenciais inválidas
        SsoException: Erro ao chamar SSO
    """
    # Chamar SSO externo
    sso_response = sso_service.autenticar(username, password, system)

    if not sso_response.get('success'):
        raise InvalidCredentialsException(username)

    # Gerar JWT local baseado na resposta do SSO
    token_sso = sso_response.get('token')

    # Extrair informações do usuário
    user_info = sso_response.get('user_info') or {
        'username': username,
        'name': username,
        'permissions': ['USUARIO']
    }

    # Gerar JWT local (assinado com nossa chave)
    token_local = jwt_provider.gerar_token(user_info)

    if ENABLE_JWT_DEBUG:
        print(f"[OK] JWT local gerado para {username}")

    return {
        'token': token_local,
        'user': {
            'username': user_info.get('username', username),
            'name': user_info.get('name', username),
            'permissions': user_info.get('permissions', ['USUARIO'])
        },
        'sso_token': token_sso,
        'sso_app_token': sso_response.get('app_token'),
        'sso_user_token': sso_response.get('user_token'),
        'sso_id': sso_response.get('sso_id'),
        'tenant_id': sso_response.get('tenant_id')
    }


# ==================== DECORATORS DE PROTEÇÃO ====================

def autenticacao_requerida(f):
    """
    Decorator para proteger endpoints com JWT
    
    Uso:
        @autenticacao_requerida
        def meu_endpoint():
            user = g.user
    """
    @wraps(f)
    def decorador(*args, **kwargs):
        # Extrair token do header
        auth_header = request.headers.get('Authorization', '')
        if not auth_header:
            return jsonify({'error': 'Token não fornecido'}), 401

        # Validar formato "Bearer <token>"
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Authorization header inválido'}), 401

        token = parts[1]

        # Validar token
        try:
            payload = jwt_provider.validar_token(token)

            # Armazenar no contexto
            g.token = token
            g.user = {
                'username': payload.get('username'),
                'permissions': payload.get('permissions', [])
            }

        except Exception as e:
            return jsonify({'error': 'Token inválido ou expirado'}), 401

        return f(*args, **kwargs)

    return decorador


# ==================== ENDPOINTS ====================

def registrar_endpoints_auth(app):
    """Registra endpoints de autenticação na app"""

    @app.route('/api/auth/login', methods=['POST'])
    def login():
        """
        Login via SSO
        
        Request JSON:
        {
            "username": "joao",
            "password": "Senha@123",
            "system": "WORKPLAYER" (opcional)
        }
        
        Response 200:
        {
            "token": "eyJ0eXAi...",
            "user": {
                "username": "joao",
                "name": "João Silva",
                "permissions": ["USUARIO"]
            }
        }
        
        Response 401/400/503:
        {
            "error": "Mensagem de erro em português"
        }
        """
        try:
            dados = request.json or {}
            username = dados.get('username', '').strip()
            password = dados.get('password', '').strip()
            system = dados.get('system')
            remember_me = bool(dados.get('remember_me', False))

            # Validação básica
            if not username or not password:
                return jsonify({'error': 'Username e password são obrigatórios'}), 400

            # Rate limiting
            chave_rate_limit = f"{request.remote_addr}:{username}"

            if _checar_bloqueio_login(chave_rate_limit):
                return jsonify({
                    'error': 'Muitas tentativas de login. Tente novamente em alguns minutos.'
                }), 429

            if ENABLE_JWT_DEBUG:
                print(f"\n🔑 Iniciando login para {username}")

            # Autenticar via SSO
            try:
                login_response = autenticar_com_sso(username, password, system)

                # Sucesso
                _limpar_falhas_login(chave_rate_limit)

                resposta = jsonify(login_response)

                # Configurar cookie com token (opcional, para CSRF protection)
                expiration_hours = REMEMBER_ME_TOKEN_EXPIRATION_HOURS if remember_me else TOKEN_EXPIRATION_HOURS

                resposta.set_cookie(
                    'auth_token',
                    login_response['token'],
                    max_age=expiration_hours * 3600,
                    httponly=True,
                    secure=COOKIE_SECURE,
                    samesite=COOKIE_SAMESITE,
                    path='/api'
                )

                if ENABLE_JWT_DEBUG:
                    print(f"[OK] Login bem-sucedido para {username}")

                return resposta, 200

            except InvalidCredentialsException as e:
                _registrar_falha_login(chave_rate_limit)
                if ENABLE_JWT_DEBUG:
                    print(f"[ERRO] Credenciais invalidas: {e.message}")
                return jsonify({'error': 'Senha ou Usuário Inválido'}), 401

            except SsoTimeoutException as e:
                if ENABLE_JWT_DEBUG:
                    print(f"⏱️ Timeout SSO: {str(e)}")
                return jsonify({'error': 'SSO indisponível (timeout). Tente novamente.'}), 504

            except SsoException as e:
                if ENABLE_JWT_DEBUG:
                    print(f"[ERRO] Erro SSO: {str(e)}")
                if e.status_code == 401:
                    _registrar_falha_login(chave_rate_limit)
                    return jsonify({'error': 'Senha ou Usuário Inválido'}), 401
                return jsonify({'error': f'Erro ao autenticar com SSO: {e.message}'}), 503

        except Exception as e:
            if ENABLE_JWT_DEBUG:
                print(f"[ERRO] Erro inesperado: {str(e)}")
            return jsonify({'error': 'Erro interno do servidor'}), 500

    @app.route('/api/auth/validate', methods=['GET'])
    def validate():
        """
        Valida um JWT
        
        Header:
        Authorization: Bearer <token>
        
        Response 200:
        {
            "valid": true
        }
        
        Response 401:
        {
            "valid": false
        }
        """
        auth_header = request.headers.get('Authorization', '')

        if not auth_header:
            return jsonify({'valid': False}), 401

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'valid': False}), 401

        token = parts[1]

        try:
            jwt_provider.validar_token(token)
            return jsonify({'valid': True}), 200
        except Exception:
            return jsonify({'valid': False}), 401

    @app.route('/api/auth/user', methods=['GET'])
    @autenticacao_requerida
    def get_user():
        """
        Obtém informações do usuário autenticado
        
        Header:
        Authorization: Bearer <token>
        
        Response 200:
        {
            "username": "joao",
            "name": "João Silva",
            "permissions": ["USUARIO"]
        }
        """
        if not hasattr(g, 'user'):
            return jsonify({'error': 'Usuário não encontrado'}), 404

        return jsonify(g.user), 200

    @app.route('/api/auth/logout', methods=['POST'])
    @autenticacao_requerida
    def logout():
        """
        Logout (simplesmente remove token do lado do cliente)
        
        Response 200:
        {
            "message": "Logout realizado com sucesso"
        }
        """
        resposta = jsonify({'message': 'Logout realizado com sucesso'})
        resposta.delete_cookie('auth_token', path='/api')

        if ENABLE_JWT_DEBUG:
            user = g.user.get('username') if hasattr(g, 'user') else 'desconhecido'
            print(f"👋 Logout de {user}")

        return resposta, 200

    @app.route('/api/auth/refresh', methods=['POST'])
    @autenticacao_requerida
    def refresh():
        """
        Renova o JWT com validade estendida
        
        Header:
        Authorization: Bearer <token>
        
        Response 200:
        {
            "token": "novo_jwt_com_validade_estendida"
        }
        """
        try:
            if not hasattr(g, 'user'):
                return jsonify({'error': 'Usuário não encontrado'}), 404

            # Criar novo token
            user_info = {
                'username': g.user.get('username'),
                'permissions': g.user.get('permissions', [])
            }

            novo_token = jwt_provider.gerar_token(user_info)

            return jsonify({'token': novo_token}), 200

        except Exception as e:
            if ENABLE_JWT_DEBUG:
                print(f"[ERRO] Erro ao renovar token: {str(e)}")
            return jsonify({'error': 'Erro ao renovar token'}), 500
