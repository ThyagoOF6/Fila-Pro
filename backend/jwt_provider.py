"""
Serviço de geração e validação de JWT
Utiliza PyJWT com algoritmo HS256
"""
import jwt
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from config import (
    JWT_TOKEN_SIGNING_KEY,
    JWT_TOKEN_ISSUER,
    JWT_TOKEN_EXPIRATION_HOURS,
    ENABLE_JWT_DEBUG
)
from exceptions import InvalidTokenException, ExpiredTokenException


class JwtProvider:
    """Provedor centralizado de JWT"""

    ALGORITHM = 'HS256'

    @staticmethod
    def gerar_token(user_info: Dict[str, Any]) -> str:
        """
        Gera um JWT para o usuário

        Args:
            user_info: Informações do usuário

        Returns:
            Token JWT assinado

        Raises:
            ValueError: Se configuração inválida
        """
        now = datetime.utcnow()
        expiration = now + timedelta(hours=JWT_TOKEN_EXPIRATION_HOURS)

        payload = {
            'username': user_info['username'],
            'sub': user_info['username'],  # subject
            'iat': now,  # issued at
            'exp': expiration,  # expiration
            'iss': JWT_TOKEN_ISSUER,  # issuer
            'permissions': user_info.get('permissions') or []
        }

        try:
            token = jwt.encode(
                payload,
                JWT_TOKEN_SIGNING_KEY,
                algorithm=JwtProvider.ALGORITHM
            )

            if ENABLE_JWT_DEBUG:
                print(f"[OK] JWT gerado para {user_info['username']}")
                print(f"   Expira em: {expiration}")

            return token

        except Exception as e:
            raise ValueError(f"Erro ao gerar JWT: {str(e)}")

    @staticmethod
    def validar_token(token: str) -> Optional[Dict[str, Any]]:
        """
        Valida e decodifica um JWT

        Args:
            token: Token JWT a validar

        Returns:
            Payload decodificado ou None se inválido

        Raises:
            InvalidTokenException: Se token está malformado
            ExpiredTokenException: Se token expirou
        """
        try:
            # Decodificar e validar assinatura
            payload = jwt.decode(
                token,
                JWT_TOKEN_SIGNING_KEY,
                algorithms=[JwtProvider.ALGORITHM],
                issuer=JWT_TOKEN_ISSUER
            )

            if ENABLE_JWT_DEBUG:
                print(f"[OK] JWT valido para {payload.get('username')}")

            return payload

        except jwt.ExpiredSignatureError:
            if ENABLE_JWT_DEBUG:
                print(f"⏰ JWT expirado")
            raise ExpiredTokenException()

        except jwt.InvalidTokenError as e:
            if ENABLE_JWT_DEBUG:
                print(f"[ERRO] JWT invalido: {str(e)}")
            raise InvalidTokenException(str(e))

        except Exception as e:
            if ENABLE_JWT_DEBUG:
                print(f"[ERRO] Erro ao validar JWT: {str(e)}")
            raise InvalidTokenException(str(e))

    @staticmethod
    def decodificar_sem_validacao(token: str) -> Optional[Dict[str, Any]]:
        """
        Decodifica JWT sem validar assinatura (apenas para inspeção)
        Nao usar em producao para autenticacao

        Args:
            token: Token JWT

        Returns:
            Payload ou None
        """
        try:
            payload = jwt.decode(
                token,
                options={"verify_signature": False}
            )
            return payload
        except Exception:
            return None

    @staticmethod
    def extrair_username(token: str) -> Optional[str]:
        """
        Extrai username do JWT sem validar (uso seguro)

        Args:
            token: Token JWT

        Returns:
            Username ou None
        """
        try:
            payload = JwtProvider.validar_token(token)
            return payload.get('username') if payload else None
        except:
            return None

    @staticmethod
    def tempo_expiracao_relativo(token: str) -> Optional[str]:
        """
        Retorna tempo até expiração em formato legível

        Args:
            token: Token JWT

        Returns:
            String tipo "2h 30m" ou None se expirado
        """
        try:
            payload = JwtProvider.validar_token(token)
            exp_timestamp = payload.get('exp')
            if not exp_timestamp:
                return None

            exp_datetime = datetime.fromtimestamp(exp_timestamp)
            delta = exp_datetime - datetime.utcnow()

            if delta.total_seconds() <= 0:
                return "Expirado"

            hours, remainder = divmod(int(delta.total_seconds()), 3600)
            minutes = remainder // 60

            if hours > 0:
                return f"{hours}h {minutes}m"
            else:
                return f"{minutes}m"

        except:
            return None


# Instância singleton
jwt_provider = JwtProvider()
