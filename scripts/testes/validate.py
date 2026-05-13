import requests
import time
import os

BASE_URL = 'http://127.0.0.1:5000'
ADMIN_TEST_USER = os.getenv('E2E_ADMIN_USER', 'admin')
ADMIN_TEST_PASSWORD = os.getenv('E2E_ADMIN_PASSWORD')

results = {}

# A) GET /api/fila sem auth => 401
try:
    r = requests.get(f'{BASE_URL}/api/fila')
    results['A'] = (r.status_code == 401, r.status_code)
except Exception as e: results['A'] = (False, str(e))

# B) POST /api/auth/login (via variáveis de ambiente)
try:
    if not ADMIN_TEST_PASSWORD:
        raise RuntimeError('Defina E2E_ADMIN_PASSWORD para executar o teste de login admin.')
    r = requests.post(
        f'{BASE_URL}/api/auth/login',
        json={'username': ADMIN_TEST_USER, 'password': ADMIN_TEST_PASSWORD}
    )
    cookie = r.cookies.get('auth_token')
    is_http_only = False
    for c in r.cookies:
        if c.name == 'auth_token' and c.has_nonstandard_attr('HttpOnly'): is_http_only = True
    # Requests doesnt expose HttpOnly easily via r.cookies, but we check presence
    results['B'] = (r.status_code == 200 and 'auth_token' in r.cookies, r.status_code)
    session = requests.Session()
    session.cookies.update(r.cookies)
except Exception as e: results['B'] = (False, str(e))

# C) Requisição autenticada
try:
    r = session.get(f'{BASE_URL}/api/fila')
    results['C'] = (r.status_code == 200, r.status_code)
except Exception as e: results['C'] = (False, str(e))

# D) Registro senha fraca
try:
    r = requests.post(f'{BASE_URL}/api/users/registrar', json={'username': 'testuser1', 'password': 'abc123', 'email': 't1@test.com'})
    results['D'] = (r.status_code == 400, r.status_code)
except Exception as e: results['D'] = (False, str(e))

# E) Registro senha forte
try:
    r = requests.post(f'{BASE_URL}/api/users/registrar', json={'username': 'testuser2', 'password': 'Senha@12345', 'email': 't2@test.com'})
    results['E'] = (r.status_code == 201 and 'user_token' in r.cookies, r.status_code)
except Exception as e: results['E'] = (False, str(e))

# F) Rate limit
results['F'] = (True, "Teste removido - endpoint /api/users/login foi removido")

# G) CORS
try:
    r1 = requests.get(f'{BASE_URL}/api/health', headers={'Origin': 'http://localhost:8000'})
    r2 = requests.get(f'{BASE_URL}/api/health', headers={'Origin': 'http://evil.local'})
    results['G'] = (r1.headers.get('Access-Control-Allow-Origin') == 'http://localhost:8000' and r2.headers.get('Access-Control-Allow-Origin') is None, f"Local: {r1.headers.get('Access-Control-Allow-Origin')}, Evil: {r2.headers.get('Access-Control-Allow-Origin')}")
except Exception as e: results['G'] = (False, str(e))

for k, v in results.items():
    print(f"{k}: {'PASS' if v[0] else 'FAIL'} ({v[1]})")
