"""
Middleware JWT para proteger rotas
Valida Bearer token em Authorization header
"""
from functools import wraps
from flask import request, jsonify, g
from jwt_provider import jwt_provider
from exceptions import UnauthorizedException, InvalidTokenException, ExpiredTokenException


# Rotas públicas (não requerem autenticação)
PUBLIC_ROUTES = {
    '/api/auth/login',
    '/api/auth/validate',
    '/api/notificacoes/stream',
    '/api/health',
    '/api/error',
    '/health',
    '/actuator/health',
}

# Prefixos públicos: rotas de usuário usam autenticação própria (cookie user_token)
PUBLIC_ROUTE_PREFIXES = (
    '/api/users',
)


def _extrair_token_do_header() -> str:
    """
    Extrai token do header Authorization: Bearer <token>

    Returns:
        Token ou None

    Raises:
        UnauthorizedException: Se formato inválido
    """
    auth_header = request.headers.get('Authorization', '')

    if not auth_header:
        return None

    # Validar formato "Bearer <token>"
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        raise UnauthorizedException("Authorization header deve ter formato 'Bearer <token>'")

    return parts[1]


def _eh_rota_publica(path: str) -> bool:
    """
    Verifica se rota é pública

    Args:
        path: Caminho da requisição

    Returns:
        True se pública
    """
    normalized_path = path.rstrip('/') or '/'
    normalized_public_routes = {route.rstrip('/') or '/' for route in PUBLIC_ROUTES}
    if normalized_path in normalized_public_routes:
        return True

    return any(normalized_path.startswith(prefix) for prefix in PUBLIC_ROUTE_PREFIXES)


def jwt_required(f):
    """
    Decorator para proteger endpoints com JWT

    Uso:
        @app.route('/api/protected')
        @jwt_required
        def protected_route():
            user = g.user
            ...
    """
    @wraps(f)
    def decorador(*args, **kwargs):
        # Verificar se rota é pública
        if _eh_rota_publica(request.path):
            return f(*args, **kwargs)

        # Extrair token
        try:
            token = _extrair_token_do_header()
        except UnauthorizedException as e:
            return jsonify({'error': e.message}), 401

        if not token:
            return jsonify({'error': 'Authorization header faltando ou inválido'}), 401

        # Validar token
        try:
            payload = jwt_provider.validar_token(token)

            # Armazenar no contexto
            g.token = token
            g.user = {
                'username': payload.get('username'),
                'permissions': payload.get('permissions', [])
            }

        except (InvalidTokenException, ExpiredTokenException) as e:
            return jsonify({'error': e.message}), 401
        except Exception as e:
            return jsonify({'error': 'Erro ao validar token'}), 401

        return f(*args, **kwargs)

    return decorador


class JwtAuthenticationMiddleware:
    """
    Middleware Flask para validação automática de JWT

    Uso em app.py:
        middleware = JwtAuthenticationMiddleware(app)
    """

    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Registra middleware na aplicação"""
        app.before_request(self._validar_requisicao)
        app.teardown_appcontext(self._limpar_contexto)

    def _validar_requisicao(self):
        """Called antes de cada requisição"""
        # OPTIONS (preflight) não precisa de validação
        if request.method == 'OPTIONS':
            return

        # Se rota pública, permitir
        if _eh_rota_publica(request.path):
            return

        # Extrair e validar token
        try:
            token = _extrair_token_do_header()

            if not token:
                return {
                    'error': 'Token não fornecido',
                    'valid': False
                }, 401

            # Validar
            payload = jwt_provider.validar_token(token)

            # Armazenar no contexto
            g.token = token
            g.user = {
                'username': payload.get('username'),
                'permissions': payload.get('permissions', [])
            }

        except (InvalidTokenException, ExpiredTokenException) as e:
            return {
                'error': e.message,
                'valid': False
            }, 401

        except Exception as e:
            return {
                'error': 'Erro ao validar token',
                'valid': False
            }, 401

    def _limpar_contexto(self, exc=None):
        """Cleanup após requisição"""
        # Limpar dados sensíveis
        if hasattr(g, 'token'):
            delattr(g, 'token')
        if hasattr(g, 'user'):
            delattr(g, 'user')
