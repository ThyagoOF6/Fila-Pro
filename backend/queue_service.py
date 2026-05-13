"""
Queue Service - Gerenciamento de fila com SQLite

Responsabilidades:
- Obter fila atual
- Adicionar usuário na fila
- Chamar próxima pessoa
- Remover usuário da fila
- Notificações em tempo real no app (SSE)
"""

import sqlite3
from db_oracle import get_connection
from notification_hub import publicar_evento


class FilaException(Exception):
    """Exceção base para erros da fila."""
    pass


class UsuarioNaoEncontradoException(FilaException):
    """Usuário não encontrado."""
    pass


class FilaVaziaException(FilaException):
    """Fila está vazia."""
    pass


class UsuarioJaNaFilaException(FilaException):
    """Usuário já está na fila."""
    pass


def _publicar_notificacao(tipo, titulo, mensagem, payload=None, target_usernames=None):
    """Publica notificacao in-app sem depender de provedores externos."""
    try:
        publicar_evento(tipo, titulo, mensagem, payload or {}, target_usernames=target_usernames)
    except Exception as e:
        print(f"[Notificacao] Falha ao publicar evento in-app: {str(e)}")


def _to_iso(value):
    """Converte datetime/string para formato ISO quando possível."""
    if value is None:
        return None
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    return str(value)


def obter_fila_atual():
    """Retorna a fila atual ordenada por posição."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT f.id, f.usuario_id, f.posicao, f.status, f.criado_em,
                   u.nome, u.username
            FROM fila f
            JOIN fila_usuarios u ON f.usuario_id = u.id
            WHERE REPLACE(LOWER(TRIM(f.status)), ' ', '_') NOT IN ('finalizado', 'cancelado', 'atendido', 'ausente')
            ORDER BY f.posicao ASC
            '''
        )

        fila = []
        for row in cursor.fetchall():
            fila.append(
                {
                    'id': row[0],
                    'usuario_id': row[1],
                    'posicao': row[2],
                    'status': row[3],
                    'criado_em': _to_iso(row[4]),
                    'nome': row[5],
                    'username': row[6],
                }
            )

        cursor.close()
        conn.close()
        return fila

    except Exception as e:
        raise FilaException(f'Erro ao obter fila: {str(e)}')


def adicionar_na_fila(nome, username):
    """Adiciona usuário na fila."""
    if not nome or not username:
        raise FilaException('Nome e username são obrigatórios')

    try:
        conn = get_connection()
        cursor = conn.cursor()

        username_limpo = str(username).strip().lower()

        cursor.execute('SELECT id FROM fila_usuarios WHERE LOWER(username) = ?', (username_limpo,))
        usuario = cursor.fetchone()

        if usuario:
            usuario_id = usuario[0]
        else:
            try:
                cursor.execute(
                    'INSERT INTO fila_usuarios (nome, username, criado_em) VALUES (?, ?, CURRENT_TIMESTAMP)',
                    (nome, username_limpo),
                )
                usuario_id = cursor.lastrowid
                conn.commit()
            except sqlite3.IntegrityError:
                cursor.execute('SELECT id FROM fila_usuarios WHERE LOWER(username) = ?', (username_limpo,))
                usuario_existente = cursor.fetchone()
                if not usuario_existente:
                    raise
                usuario_id = usuario_existente[0]

        cursor.execute(
            "SELECT COUNT(*) FROM fila WHERE usuario_id = ? "
            "AND REPLACE(LOWER(TRIM(status)), ' ', '_') NOT IN ('finalizado', 'cancelado', 'atendido', 'ausente')",
            (usuario_id,),
        )
        if cursor.fetchone()[0] > 0:
            raise UsuarioJaNaFilaException(f'{nome}, você já está na fila!')

        cursor.execute(
            "SELECT COALESCE(MAX(posicao), 0) FROM fila "
            "WHERE REPLACE(LOWER(TRIM(status)), ' ', '_') NOT IN ('finalizado', 'cancelado', 'atendido', 'ausente')"
        )
        nova_posicao = int(cursor.fetchone()[0]) + 1

        cursor.execute(
            "INSERT INTO fila (usuario_id, posicao, status, criado_em) VALUES (?, ?, 'aguardando', CURRENT_TIMESTAMP)",
            (usuario_id, nova_posicao),
        )
        conn.commit()

        cursor.execute(
            'INSERT INTO historico (usuario_id, inicio, fim, duracao_minutos) VALUES (?, CURRENT_TIMESTAMP, NULL, NULL)',
            (usuario_id,),
        )
        conn.commit()

        cursor.close()
        conn.close()

        mensagem = f'[OK] {nome}, você foi adicionado à fila! Sua posição é #{nova_posicao}.'
        _publicar_notificacao(
            'fila_atualizada',
            'Nova entrada na fila',
            mensagem,
            {
                'usuario_id': usuario_id,
                'nome': nome,
                'username': username_limpo,
                'posicao': nova_posicao,
            },
            target_usernames=[username_limpo],
        )

        return {'mensagem': f'{nome} adicionado à fila', 'posicao': nova_posicao, 'usuario_id': usuario_id}

    except UsuarioJaNaFilaException:
        raise
    except sqlite3.Error as e:
        raise FilaException(f'Erro ao adicionar na fila: {str(e)}')
    except Exception as e:
        raise FilaException(f'Erro inesperado: {str(e)}')


def proxima_pessoa():
    """Chama a próxima pessoa da fila e publica notificação in-app."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT f.id, f.usuario_id
            FROM fila f
            WHERE REPLACE(LOWER(TRIM(f.status)), ' ', '_') = 'em_uso'
            LIMIT 1
            '''
        )
        em_uso = cursor.fetchone()

        if em_uso:
            fila_id_anterior, usuario_id_anterior = em_uso
            cursor.execute(
                "UPDATE fila SET status = 'finalizado', fim_uso = CURRENT_TIMESTAMP WHERE id = ?",
                (fila_id_anterior,),
            )
            cursor.execute(
                '''
                UPDATE historico
                SET fim = CURRENT_TIMESTAMP,
                    duracao_minutos = CAST((julianday(CURRENT_TIMESTAMP) - julianday(inicio)) * 24 * 60 AS INTEGER)
                WHERE usuario_id = ? AND fim IS NULL
                ''',
                (usuario_id_anterior,),
            )
            conn.commit()

        cursor.execute(
            '''
            SELECT f.id, f.usuario_id, u.nome, u.username, f.posicao
            FROM fila f
            JOIN fila_usuarios u ON f.usuario_id = u.id
            WHERE REPLACE(LOWER(TRIM(f.status)), ' ', '_') = 'aguardando'
            ORDER BY f.posicao ASC
            LIMIT 1
            '''
        )
        resultado = cursor.fetchone()

        if not resultado:
            raise FilaVaziaException('Fila vazia')

        fila_id, usuario_id, nome, username, posicao = resultado

        cursor.execute("UPDATE fila SET status = 'em_uso', inicio_uso = CURRENT_TIMESTAMP WHERE id = ?", (fila_id,))
        conn.commit()

        cursor.execute(
            '''
            UPDATE fila
            SET posicao = posicao - 1
            WHERE REPLACE(LOWER(TRIM(status)), ' ', '_') IN ('aguardando', 'em_uso') AND posicao > 1
            '''
        )
        conn.commit()

        cursor.close()
        conn.close()

        mensagem = f'[OK] {nome}, é a sua vez de usar o FilaPro!\n\nAvise quando terminar para chamar a próxima pessoa.'
        _publicar_notificacao(
            'sua_vez',
            'Sua vez na fila',
            mensagem,
            {
                'usuario_id': usuario_id,
                'nome': nome,
                'username': username,
                'posicao_anterior': posicao,
            },
            target_usernames=[username],
        )

        return {'usuario_id': usuario_id, 'nome': nome, 'posicao_anterior': posicao}

    except FilaVaziaException:
        raise
    except sqlite3.Error as e:
        raise FilaException(f'Erro ao chamar próxima pessoa: {str(e)}')
    except Exception as e:
        raise FilaException(f'Erro inesperado: {str(e)}')


def remover_da_fila(fila_id):
    """Remove usuário da fila."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT f.id, f.usuario_id, f.posicao, u.nome, u.username
            FROM fila f
            JOIN fila_usuarios u ON f.usuario_id = u.id
            WHERE f.id = ? AND REPLACE(LOWER(TRIM(f.status)), ' ', '_') != 'finalizado'
            ''',
            (fila_id,),
        )
        resultado = cursor.fetchone()
        if not resultado:
            raise UsuarioNaoEncontradoException('Usuário não encontrado na fila')

        fila_id_result, usuario_id, posicao_removida, nome, username = resultado
        username_limpo = str(username or '').strip().lower()

        cursor.execute('UPDATE fila SET status = ? WHERE id = ?', ('cancelado', fila_id))
        conn.commit()

        cursor.execute(
            '''
            UPDATE fila SET posicao = posicao - 1
            WHERE REPLACE(LOWER(TRIM(status)), ' ', '_') IN ('aguardando', 'em_uso') AND posicao > ?
            ''',
            (posicao_removida,),
        )
        conn.commit()

        cursor.execute('SELECT COUNT(*) FROM historico WHERE usuario_id = ? AND fim IS NULL', (usuario_id,))
        if cursor.fetchone()[0] > 0:
            cursor.execute(
                '''
                UPDATE historico SET fim = CURRENT_TIMESTAMP,
                       duracao_minutos = CAST((julianday(CURRENT_TIMESTAMP) - julianday(inicio)) * 24 * 60 AS INTEGER)
                WHERE usuario_id = ? AND fim IS NULL
                ''',
                (usuario_id,),
            )
            conn.commit()

        cursor.close()
        conn.close()

        mensagem = f"❌ {nome}, você foi removido da fila."
        _publicar_notificacao(
            'fila_atualizada',
            'Usuario removido da fila',
            mensagem,
            {
                'usuario_id': usuario_id,
                'nome': nome,
                'username': username_limpo,
                'posicao_removida': posicao_removida,
            },
            target_usernames=[username_limpo] if username_limpo else None,
        )

        return {
            'mensagem': f'{nome} removido da fila',
            'usuario_id': usuario_id,
            'posicao_removida': posicao_removida,
        }

    except (UsuarioNaoEncontradoException, FilaException) as e:
        raise e
    except sqlite3.Error as e:
        raise FilaException(f'Erro ao remover da fila: {str(e)}')
    except Exception as e:
        raise FilaException(f'Erro inesperado: {str(e)}')


def obter_historico(usuario_id=None):
    """Obtém histórico de uso."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        if usuario_id:
            cursor.execute(
                '''
                SELECT h.id, h.usuario_id, u.nome, h.inicio, h.fim, h.duracao_minutos
                FROM historico h
                JOIN fila_usuarios u ON h.usuario_id = u.id
                WHERE h.usuario_id = ?
                ORDER BY h.inicio DESC
                ''',
                (usuario_id,),
            )
        else:
            cursor.execute(
                '''
                SELECT h.id, h.usuario_id, u.nome, h.inicio, h.fim, h.duracao_minutos
                FROM historico h
                JOIN fila_usuarios u ON h.usuario_id = u.id
                ORDER BY h.inicio DESC
                '''
            )

        historico = []
        for row in cursor.fetchall():
            historico.append(
                {
                    'id': row[0],
                    'usuario_id': row[1],
                    'nome': row[2],
                    'inicio': _to_iso(row[3]),
                    'fim': _to_iso(row[4]),
                    'duracao_minutos': row[5],
                }
            )

        cursor.close()
        conn.close()

        return historico

    except Exception as e:
        raise FilaException(f'Erro ao obter histórico: {str(e)}')


def limpar_fila():
    """Limpa a fila (cancela todos os usuários aguardando)."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT f.id, u.nome FROM fila f
            JOIN fila_usuarios u ON f.usuario_id = u.id
            WHERE REPLACE(LOWER(TRIM(f.status)), ' ', '_') = 'aguardando'
            '''
        )
        usuarios = cursor.fetchall()

        cursor.execute(
            "UPDATE fila SET status = ? "
            "WHERE REPLACE(LOWER(TRIM(status)), ' ', '_') = ?",
            ('cancelado', 'aguardando'),
        )
        conn.commit()

        cursor.execute('UPDATE fila SET posicao = 0 WHERE status = ?', ('cancelado',))
        conn.commit()

        cursor.close()
        conn.close()

        for fila_id, nome in usuarios:
            mensagem = f"⚠️ {nome}, a fila foi limpa."
            _publicar_notificacao(
                'fila_limpada',
                'Fila limpa',
                mensagem,
                {'nome': nome, 'fila_id': fila_id},
            )

        return {'mensagem': 'Fila limpa', 'cancelados': len(usuarios)}

    except Exception as e:
        raise FilaException(f'Erro ao limpar fila: {str(e)}')
