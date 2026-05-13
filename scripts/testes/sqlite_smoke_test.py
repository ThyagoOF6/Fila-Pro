#!/usr/bin/env python3
"""Smoke test local para validar fluxos principais em SQLite."""
import os
import sys
import time

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BACKEND_DIR = os.path.join(ROOT_DIR, 'backend')
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import app  # noqa: E402


def assert_status(resp, expected, label):
    if resp.status_code != expected:
        raise AssertionError(f"{label}: esperado {expected}, obtido {resp.status_code}. Body={resp.get_data(as_text=True)}")


def main():
    username = f"sqlite_user_{int(time.time())}"
    password = "Senha@12345"

    with app.test_client() as client:
        resp = client.post('/api/users/registrar', json={'username': username, 'password': password})
        assert_status(resp, 201, 'registro usuario')
        data = resp.get_json() or {}
        token = data.get('token')
        if not token:
            raise AssertionError('token de usuario nao retornado no registro')

        headers = {'Authorization': f'Bearer {token}'}

        resp = client.get('/api/users/me', headers=headers)
        assert_status(resp, 200, 'perfil usuario')

        resp = client.post('/api/users/entrar-fila', headers=headers)
        if resp.status_code not in (200, 201):
            raise AssertionError(f"entrar fila: esperado 200/201, obtido {resp.status_code}. Body={resp.get_data(as_text=True)}")

        resp = client.get('/api/users/posicao-fila', headers=headers)
        assert_status(resp, 200, 'posicao fila')

        resp = client.get('/api/users/historico', headers=headers)
        assert_status(resp, 200, 'historico usuario')

        resp = client.post('/api/users/sair-fila', headers=headers)
        if resp.status_code not in (200, 404):
            raise AssertionError(f"sair fila: esperado 200/404, obtido {resp.status_code}. Body={resp.get_data(as_text=True)}")

        resp = client.post('/api/users/logout', headers=headers)
        assert_status(resp, 200, 'logout usuario')

    print('[OK] Smoke test SQLite concluido com sucesso.')


if __name__ == '__main__':
    main()
