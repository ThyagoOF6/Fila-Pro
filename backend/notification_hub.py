"""
Hub de notificacoes em tempo real (SSE)
Mantem inscritos em memoria e publica eventos para clientes conectados.
"""

from datetime import datetime
from queue import Queue, Full
from threading import Lock
from typing import Dict, Iterable, Optional, Set, Tuple
import uuid


_SUBSCRIBERS: Dict[str, Dict] = {}
_LOCK = Lock()


def _normalizar_username(username: Optional[str]) -> str:
    return str(username or '').strip().lower()


def registrar_inscrito(username: str) -> Tuple[str, Queue]:
    """Registra um cliente SSE e retorna (subscriber_id, queue)."""
    subscriber_id = str(uuid.uuid4())
    event_queue: Queue = Queue(maxsize=100)
    username_norm = _normalizar_username(username)

    with _LOCK:
        _SUBSCRIBERS[subscriber_id] = {
            'username': username_norm,
            'queue': event_queue,
            'created_at': datetime.utcnow().isoformat()
        }

    return subscriber_id, event_queue


def remover_inscrito(subscriber_id: str) -> None:
    """Remove um cliente SSE do hub."""
    with _LOCK:
        _SUBSCRIBERS.pop(subscriber_id, None)


def publicar_evento(
    event_type: str,
    title: str,
    message: str,
    payload: Optional[dict] = None,
    target_usernames: Optional[Iterable[str]] = None,
) -> int:
    """
    Publica um evento para os clientes conectados.

    Se target_usernames for informado, entrega apenas para usernames listados.

    Returns:
        int: quantidade de inscritos que receberam o evento.
    """
    evento = {
        'id': str(uuid.uuid4()),
        'type': event_type,
        'title': title,
        'message': message,
        'payload': payload or {},
        'timestamp': datetime.utcnow().isoformat()
    }

    delivered = 0
    destinatarios: Optional[Set[str]] = None
    if target_usernames is not None:
        destinatarios = {
            _normalizar_username(username)
            for username in target_usernames
            if _normalizar_username(username)
        }

    with _LOCK:
        subscribers = list(_SUBSCRIBERS.values())

    for subscriber in subscribers:
        if destinatarios is not None and subscriber.get('username') not in destinatarios:
            continue

        queue = subscriber['queue']
        try:
            queue.put_nowait(evento)
            delivered += 1
        except Full:
            # Se a fila estiver lotada, descartamos este evento para evitar bloqueio.
            continue

    return delivered
