from flask import Flask, request, jsonify, g, Response, stream_with_context
from flask_cors import CORS
from datetime import datetime
import json
import os
from queue import Empty
from dotenv import load_dotenv

# Carregar config antes de qualquer outra coisa
load_dotenv()
import config  # Valida e carrega SSO + JWT config

from db_init import init_db
from jwt_middleware import JwtAuthenticationMiddleware
from jwt_provider import jwt_provider
from notification_hub import registrar_inscrito, remover_inscrito
from queue_service import (
    obter_fila_atual,
    adicionar_na_fila,
    proxima_pessoa,
    remover_da_fila,
    obter_historico,
    limpar_fila,
    FilaException,
    FilaVaziaException,
    UsuarioJaNaFilaException
)
from auth_service_sso import (
    autenticacao_requerida,
    registrar_endpoints_auth
)
from auth_service import init_auth_db, criar_admin_padrao
from audit import init_audit_db, registrar_auditoria, registrar_endpoints_audit
from user_service import init_user_db, registrar_endpoints_usuarios, autenticacao_usuario_requerida

app = Flask(__name__)

# ==================== CORS E MIDDLEWARE ====================
allowed_origins_env = config.ALLOWED_ORIGINS
allowed_origins = [
    *allowed_origins_env,
    r'http://localhost:\d+',
    r'http://127\.0\.0\.1:\d+'
]
CORS(
    app,
    resources={r"/api/*": {"origins": allowed_origins}},
    supports_credentials=True
)


@app.after_request
def aplicar_cors_local_fallback(response):
    """Garante CORS para frontend local em qualquer porta durante desenvolvimento."""
    origin = request.headers.get('Origin', '')
    if origin.startswith('http://localhost:') or origin.startswith('http://127.0.0.1:'):
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Vary'] = 'Origin'
        response.headers.setdefault('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        response.headers.setdefault('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS')
    return response

@app.before_request
def handle_preflight():
    """Trata requisições OPTIONS (CORS preflight) antes do middleware JWT."""
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'OK'})
        origin = request.headers.get('Origin', '')
        if origin.startswith('http://localhost:') or origin.startswith('http://127.0.0.1:'):
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            response.headers['Access-Control-Allow-Headers'] = request.headers.get('Access-Control-Request-Headers', 'Content-Type, Authorization')
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
            response.headers['Vary'] = 'Origin'
        response.status_code = 200
        return response

# Registrar middleware JWT para validação automática
jwt_middleware = JwtAuthenticationMiddleware(app)

print(
    "\n[JWT MIDDLEWARE OK]\n"
    "Route protection enabled\n"
)

init_db()

# Testar conexão com SQLite
print('[INFO] Testando conexao com SQLite...')
# if not test_connection():
#     raise RuntimeError('Falha ao conectar com SQLite. Verifique SQLITE_DB_PATH no .env')

# ==================== REGISTRAR ENDPOINTS ====================

# Inicializar tabelas administrativas usadas por auditoria
init_auth_db()
criar_admin_padrao()

# Registrar endpoints de autenticação (com SSO integrado)
registrar_endpoints_auth(app)

# Registrar endpoints de auditoria
init_audit_db()
registrar_endpoints_audit(app)

# Registrar endpoints de usuários
init_user_db()
registrar_endpoints_usuarios(app)

# ==================== ENDPOINTS DA FILA ====================

@app.route('/api/fila', methods=['GET'])
@autenticacao_requerida
def obter_fila():
    """Retorna a fila atual ordenada por posição"""
    try:
        fila = obter_fila_atual()
        return jsonify(fila), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500

@app.route('/api/fila/adicionar', methods=['POST'])
@autenticacao_requerida
def adicionar_fila():
    """Adiciona usuário na fila"""
    try:
        data = request.get_json()
        nome = data.get('nome')
        username = data.get('username') or data.get('identificador')
        
        resultado = adicionar_na_fila(nome, username)
        return jsonify(resultado), 201
        
    except UsuarioJaNaFilaException as e:
        return jsonify({'erro': str(e)}), 409  # Conflict
    except FilaException as e:
        return jsonify({'erro': str(e)}), 400
    except Exception as e:
        return jsonify({'erro': f'Erro inesperado: {str(e)}'}), 500

@app.route('/api/fila/entrar-login', methods=['POST'])
@autenticacao_requerida
def entrar_fila_com_login():
    """Coloca na fila usando o usuário autenticado (sem formulário manual)."""
    try:
        user = getattr(g, 'user', {}) or {}
        username = (user.get('username') or '').strip()
        if not username:
            return jsonify({'erro': 'Usuario autenticado invalido'}), 401

        nome = username
        resultado = adicionar_na_fila(nome, username)
        return jsonify(resultado), 201
    except UsuarioJaNaFilaException as e:
        # Tratamos como sucesso idempotente para o botão de entrada direta.
        return jsonify({'mensagem': str(e)}), 200
    except FilaException as e:
        return jsonify({'erro': str(e)}), 400
    except Exception as e:
        return jsonify({'erro': f'Erro inesperado: {str(e)}'}), 500

@app.route('/api/fila/proxima', methods=['POST'])
@autenticacao_requerida
def chamar_proxima():
    """Chama a próxima pessoa da fila"""
    try:
        resultado = proxima_pessoa()
        return jsonify({
            'mensagem': f'Próxima pessoa chamada',
            'usuario': resultado['nome']
        }), 200
        
    except FilaVaziaException as e:
        return jsonify({'erro': 'Fila vazia'}), 400
    except FilaException as e:
        return jsonify({'erro': str(e)}), 500
    except Exception as e:
        return jsonify({'erro': f'Erro inesperado: {str(e)}'}), 500

@app.route('/api/fila/cancelar/<int:fila_id>', methods=['DELETE'])
@autenticacao_requerida
def cancelar_fila(fila_id):
    """Remove usuário da fila"""
    try:
        resultado = remover_da_fila(fila_id)
        return jsonify(resultado), 200
        
    except FilaException as e:
        return jsonify({'erro': str(e)}), 400
    except Exception as e:
        return jsonify({'erro': f'Erro inesperado: {str(e)}'}), 500

@app.route('/api/historico', methods=['GET'])
@autenticacao_requerida
def obter_historico_endpoint():
    """Obtém histórico de uso da fila"""
    try:
        usuario_id = request.args.get('usuario_id', type=int)
        historico = obter_historico(usuario_id)
        return jsonify(historico), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500

@app.route('/api/fila/limpar', methods=['POST'])
@autenticacao_requerida
def limpar_fila_endpoint():
    """Limpa a fila (cancela todos aguardando)"""
    try:
        user = getattr(g, 'user', {}) or {}
        permissions = user.get('permissions', []) or []
        permissions_norm = {str(p).upper() for p in permissions}
        if 'ADMIN' not in permissions_norm and 'SUPERADMIN' not in permissions_norm:
            return jsonify({'erro': 'Permissão negada: somente administradores'}), 403
        
        resultado = limpar_fila()
        return jsonify(resultado), 200
        
    except FilaException as e:
        return jsonify({'erro': str(e)}), 500
    except Exception as e:
        return jsonify({'erro': f'Erro inesperado: {str(e)}'}), 500


# ==================== NOTIFICACOES EM TEMPO REAL ====================

@app.route('/api/notificacoes/stream', methods=['GET'])
def stream_notificacoes():
    """Canal SSE para notificacoes em tempo real no app."""
    token = request.args.get('token', '').strip()
    if not token:
        return jsonify({'erro': 'Token obrigatorio'}), 401

    try:
        payload = jwt_provider.validar_token(token)
        username = payload.get('username', 'anon')
    except Exception:
        return jsonify({'erro': 'Token invalido ou expirado'}), 401

    subscriber_id, event_queue = registrar_inscrito(username)

    def gerar_eventos():
        try:
            evento_inicial = {
                'type': 'connected',
                'message': 'Canal de notificacoes conectado',
                'timestamp': datetime.utcnow().isoformat()
            }
            yield f"event: connected\ndata: {json.dumps(evento_inicial)}\n\n"

            while True:
                try:
                    evento = event_queue.get(timeout=25)
                    yield f"event: notification\ndata: {json.dumps(evento)}\n\n"
                except Empty:
                    ping = {'type': 'ping', 'timestamp': datetime.utcnow().isoformat()}
                    yield f"event: ping\ndata: {json.dumps(ping)}\n\n"
        finally:
            remover_inscrito(subscriber_id)

    headers = {
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no'
    }
    return Response(
        stream_with_context(gerar_eventos()),
        headers=headers,
        mimetype='text/event-stream'
    )

# ==================== SAÚDE DA API ====================

@app.route('/api/health', methods=['GET'])
def health():
    """Verifica saúde da API"""
    return jsonify({'status': 'OK', 'timestamp': datetime.now().isoformat()}), 200

# ==================== CATCH-ALL OPTIONS HANDLER ====================
@app.route('/api/<path:path>', methods=['OPTIONS'])
def handle_options_api(path):
    """Catch-all handler para preflight CORS em qualquer endpoint /api/*"""
    origin = request.headers.get('Origin', '')
    response = jsonify({'status': 'OK'})
    response.status_code = 200
    
    if origin.startswith('http://localhost:') or origin.startswith('http://127.0.0.1:'):
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Headers'] = request.headers.get('Access-Control-Request-Headers', 'Content-Type, Authorization')
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response.headers['Vary'] = 'Origin'
    
    return response

if __name__ == '__main__':
    host = os.getenv('APP_HOST', '127.0.0.1')
    port = int(os.getenv('APP_PORT', '5000'))
    debug_mode = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug_mode, host=host, port=port)
