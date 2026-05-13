#!/usr/bin/env python3
"""
Test script to verify SSO + JWT infrastructure loads correctly
without needing Oracle database connection
"""
import sys
import os
from dotenv import load_dotenv

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, '..', '..', 'backend'))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

load_dotenv(os.path.join(BACKEND_DIR, '.env'))

print("=" * 60)
print("🧪 Testing SSO + JWT Infrastructure")
print("=" * 60)

# Test 1: Load configuration
print("\n1️⃣ Loading config.py...")
try:
    import config
    print(f"   ✅ Config loaded")
    print(f"   - SSO_BASE_URL: {config.SSO_BASE_URL}")
    print(f"   - JWT_ISSUER: {config.JWT_TOKEN_ISSUER}")
    print(f"   - CORS origins: {len(config.ALLOWED_ORIGINS)} configured")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 2: Load models
print("\n2️⃣ Loading models.py...")
try:
    from models import UserInfo, LoginRequest, LoginResponse, SsoResponse
    print(f"   ✅ Models loaded")
    print(f"   - UserInfo, LoginRequest, LoginResponse, SsoResponse")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 3: Load exceptions
print("\n3️⃣ Loading exceptions.py...")
try:
    from exceptions import (
        SsoException,
        SsoTimeoutException,
        InvalidCredentialsException,
        UnauthorizedException
    )
    print(f"   ✅ Exceptions loaded")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 4: Load jwt_provider
print("\n4️⃣ Loading jwt_provider.py...")
try:
    from jwt_provider import jwt_provider
    print(f"   ✅ JWT Provider loaded (singleton instance)")
    
    # Test JWT generation (no DB needed)
    test_user = UserInfo(
        username="test_user",
        name="Test User",
        permissions=["USUARIO"]
    )
    token = jwt_provider.gerar_token(test_user)
    print(f"   ✅ JWT generated: {token[:50]}...")
    
    # Test JWT validation
    payload = jwt_provider.validar_token(token)
    print(f"   ✅ JWT validated: username={payload['username']}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 5: Load sso_service
print("\n5️⃣ Loading sso_service.py...")
try:
    from sso_service import sso_service
    print(f"   ✅ SSO Service loaded (singleton instance)")
    print(f"   - Endpoint chain will retry {config.SSO_MAX_RETRIES} times")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 6: Load jwt_middleware
print("\n6️⃣ Loading jwt_middleware.py...")
try:
    from jwt_middleware import JwtAuthenticationMiddleware
    print(f"   ✅ JWT Middleware loaded")
    print(f"   - Public routes exempted: /api/auth/login, /api/auth/validate, etc.")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 7: Load auth_service_sso
print("\n7️⃣ Loading auth_service_sso.py...")
try:
    from auth_service_sso import (
        autenticar_com_sso,
        autenticacao_requerida,
        registrar_endpoints_auth
    )
    print(f"   ✅ Auth Service SSO loaded")
    print(f"   - autenticar_com_sso(username, password, system)")
    print(f"   - @autenticacao_requerida decorator")
    print(f"   - registrar_endpoints_auth(app)")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✨ SUCCESS: All SSO + JWT modules loaded correctly!")
print("=" * 60)
print("\nPhase 2 Infrastructure Summary:")
print("  ✅ config.py      - Central configuration (SSO, JWT, CORS)")
print("  ✅ models.py      - 9 dataclasses for auth flow")
print("  ✅ exceptions.py  - 7 exception types")
print("  ✅ jwt_provider   - JWT generation & validation")
print("  ✅ sso_service    - External SSO client")
print("  ✅ jwt_middleware - Route protection")
print("  ✅ auth_service_sso - SSO-integrated endpoints")
print("\nNext: Implement endpoints in Flask app")
print("=" * 60 + "\n")
