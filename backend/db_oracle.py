"""Módulo de conexão SQLite.

Mantém a mesma interface pública usada no projeto:
- get_connection()
- test_connection()
- close_pool() (no-op por compatibilidade)
"""
import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv('SQLITE_DB_PATH', str(Path(__file__).resolve().parent / 'filapro.db'))


def get_connection():
    """Cria uma conexão SQLite com constraints de FK habilitadas."""
    db_file = Path(DB_PATH)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file, detect_types=sqlite3.PARSE_DECLTYPES, timeout=30)
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def close_pool():
    """Compatibilidade com implementação antiga baseada em pool."""
    return None


def test_connection():
    """Testa conexão com SQLite."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        cursor.fetchone()
        cursor.close()
        conn.close()
        print(f'[OK] Conexao SQLite bem-sucedida ({DB_PATH})')
        return True
    except Exception as e:
        print(f'[ERRO] Erro ao conectar SQLite: {e}')
        return False
