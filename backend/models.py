from typing import List
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Login:
    """Modelo para a tabela LOGIN."""
    id: int
    username: str
    password_hash: str
    created_at: datetime

@dataclass
class Fila:
    """Modelo para a tabela FILA."""
    id: int
    user_id: int
    position: int
    created_at: datetime

@dataclass
class Historico:
    """Modelo para a tabela HISTORICO."""
    id: int
    user_id: int
    action: str
    timestamp: datetime
