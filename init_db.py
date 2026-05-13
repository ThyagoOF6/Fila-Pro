"""Inicializa banco SQLite local para o projeto FilaPro."""
import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, 'backend')

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from db_init import init_db  # noqa: E402
from auth_service import init_auth_db, criar_admin_padrao  # noqa: E402
from audit import init_audit_db  # noqa: E402
from user_service import init_user_db  # noqa: E402


def main():
    init_db()
    init_auth_db()
    init_audit_db()
    init_user_db()
    criar_admin_padrao()
    print('[OK] Banco SQLite inicializado com sucesso.')


if __name__ == '__main__':
    main()
