from sqlite3 import connect
from pathlib import Path

DB_PATH = str(Path(__file__).resolve().parent / 'filapro.db')


def _column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    cols = cursor.fetchall()
    return any(col[1].lower() == column_name.lower() for col in cols)


def _ensure_column(cursor, table_name, column_name, column_def):
    if not _column_exists(cursor, table_name, column_name):
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")

def init_db():
    """Inicializa schema principal da fila em SQLite de forma idempotente."""
    conn = connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Tabela LOGIN
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS LOGIN (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 username TEXT UNIQUE NOT NULL,
                 password_hash TEXT NOT NULL,
                 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )'''
        )

        # Tabela FILA
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS FILA (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 user_id INTEGER,
                 usuario_id INTEGER,
                 posicao INTEGER,
                 status TEXT NOT NULL,
                 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                 criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                 inicio_uso TIMESTAMP,
                 fim_uso TIMESTAMP,
                 FOREIGN KEY(user_id) REFERENCES LOGIN(id)
            )'''
        )

        _ensure_column(cursor, 'FILA', 'usuario_id', 'INTEGER')
        _ensure_column(cursor, 'FILA', 'posicao', 'INTEGER')
        _ensure_column(cursor, 'FILA', 'criado_em', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
        _ensure_column(cursor, 'FILA', 'inicio_uso', 'TIMESTAMP')
        _ensure_column(cursor, 'FILA', 'fim_uso', 'TIMESTAMP')

        # Tabela auxiliar usada pelo queue_service
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS FILA_USUARIOS (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 nome TEXT NOT NULL,
                 username TEXT UNIQUE NOT NULL,
                 criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )'''
        )

        # Tabela HISTORICO
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS HISTORICO (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 user_id INTEGER NOT NULL,
                 usuario_id INTEGER,
                 inicio TIMESTAMP,
                 fim TIMESTAMP,
                 duracao_minutos INTEGER,
                 acao TEXT NOT NULL,
                 timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                 fila_id INTEGER,
                 FOREIGN KEY(user_id) REFERENCES LOGIN(id),
                 FOREIGN KEY(fila_id) REFERENCES FILA(id)
            )'''
        )

        _ensure_column(cursor, 'HISTORICO', 'usuario_id', 'INTEGER')
        _ensure_column(cursor, 'HISTORICO', 'inicio', 'TIMESTAMP')
        _ensure_column(cursor, 'HISTORICO', 'fim', 'TIMESTAMP')
        _ensure_column(cursor, 'HISTORICO', 'duracao_minutos', 'INTEGER')

        # Backfill: manter consistência entre user_id e usuario_id
        fila_tem_user_id = _column_exists(cursor, 'FILA', 'user_id')
        fila_tem_usuario_id = _column_exists(cursor, 'FILA', 'usuario_id')
        if fila_tem_user_id and fila_tem_usuario_id:
            cursor.execute('UPDATE FILA SET usuario_id = user_id WHERE usuario_id IS NULL AND user_id IS NOT NULL')

        historico_tem_user_id = _column_exists(cursor, 'HISTORICO', 'user_id')
        historico_tem_usuario_id = _column_exists(cursor, 'HISTORICO', 'usuario_id')
        if historico_tem_user_id and historico_tem_usuario_id:
            cursor.execute('UPDATE HISTORICO SET usuario_id = user_id WHERE usuario_id IS NULL AND user_id IS NOT NULL')

        conn.commit()
    finally:
        cursor.close()
        conn.close()
