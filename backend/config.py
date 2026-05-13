"""
Configuração centralizada para SSO + JWT
Lê de variáveis de ambiente com valores padrão
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ==================== SSO ====================
SSO_BASE_URL = os.getenv('SSO_BASE_URL', 'https://sso.exemplo.com')
SSO_LOGIN_ENDPOINT = os.getenv('SSO_LOGIN_ENDPOINT', '/auth/login')
SSO_SYSTEM_NAME = os.getenv('SSO_SYSTEM_NAME', 'SISTEMA_EXEMPLO')
SSO_TIMEOUT_SECONDS = int(os.getenv('SSO_TIMEOUT_SECONDS', '8'))
SSO_MAX_RETRIES = int(os.getenv('SSO_MAX_RETRIES', '0'))
SSO_RETRY_BACKOFF_MS = int(os.getenv('SSO_RETRY_BACKOFF_MS', '400'))

# ==================== JWT ====================
JWT_TOKEN_SIGNING_KEY = os.getenv('JWT_TOKEN_SIGNING_KEY')
JWT_TOKEN_ISSUER = os.getenv('JWT_TOKEN_ISSUER', 'https://api.exemplo.com')
JWT_TOKEN_EXPIRATION_HOURS = int(os.getenv('JWT_TOKEN_EXPIRATION_HOURS', '8'))

# ==================== CORS ====================
ALLOWED_ORIGINS = os.getenv(
    'ALLOWED_ORIGINS', 
    'http://localhost:8000,http://localhost:5173'
).split(',')
ALLOWED_ORIGINS = [origin.strip() for origin in ALLOWED_ORIGINS if origin.strip()]

# ==================== VALIDAÇÕES ====================
if not JWT_TOKEN_SIGNING_KEY:
    raise RuntimeError(
        '❌ JWT_TOKEN_SIGNING_KEY não configurada. '
        'Defina em .env antes de iniciar.'
    )

# ==================== LOGGING ====================
ENABLE_JWT_DEBUG = os.getenv('ENABLE_JWT_DEBUG', 'false').lower() == 'true'

print(
    "\n[SSO/JWT CONFIG LOADED]\n"
    f"SSO Base URL: {SSO_BASE_URL}\n"
    f"SSO Endpoint: {SSO_LOGIN_ENDPOINT}\n"
    f"SSO System: {SSO_SYSTEM_NAME}\n"
    f"SSO Timeout: {SSO_TIMEOUT_SECONDS}s\n"
    f"SSO Retries: {SSO_MAX_RETRIES}\n\n"
    f"JWT Issuer: {JWT_TOKEN_ISSUER}\n"
    f"JWT Expiration: {JWT_TOKEN_EXPIRATION_HOURS}h\n\n"
    f"CORS Origins: {', '.join(ALLOWED_ORIGINS)}\n"
)

APP_ENV = os.getenv('APP_ENV', 'development')

COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
COOKIE_HTTPONLY = os.getenv('COOKIE_HTTPONLY', 'true').lower() == 'true'
COOKIE_SAMESITE = os.getenv('COOKIE_SAMESITE', 'Lax')
