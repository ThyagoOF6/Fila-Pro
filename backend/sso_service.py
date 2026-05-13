"""
Serviço de integração com SSO externo
Suporta timeout, retry, fallback de endpoints e parsing flexível
"""
import requests
import json
import time
from typing import Optional
from config import (
    SSO_BASE_URL,
    SSO_LOGIN_ENDPOINT,
    SSO_SYSTEM_NAME,
    SSO_TIMEOUT_SECONDS,
    SSO_MAX_RETRIES,
    SSO_RETRY_BACKOFF_MS,
    ENABLE_JWT_DEBUG
)
from exceptions import (
    SsoException,
    SsoTimeoutException,
    SsoParserException,
    InvalidCredentialsException
)


class SsoService:
    """Serviço de autenticação com SSO externo"""

    # Endpoints alternativos para tentar (fallback)
    ENDPOINT_FALLBACKS = [
        '/kyros-sso/login',
        '/login',
        '/api/login',
        '/auth/login'
    ]

    @staticmethod
    def autenticar(username: str, password: str, system: str = None) -> dict:
        """
        Autentica usuário contra SSO externo

        Args:
            username: Nome do usuário
            password: Senha do usuário
            system: Nome do sistema (padrão: SSO_SYSTEM_NAME)

        Returns:
            Dicionário com sucesso/erro

        Raises:
            SsoException: Erro ao chamar SSO
            SsoTimeoutException: Timeout
            SsoParserException: Erro ao processar resposta
        """
        system = system or SSO_SYSTEM_NAME

        # Validação básica
        if not username or not password:
            raise InvalidCredentialsException()

        if ENABLE_JWT_DEBUG:
            print(f"\n🔐 Iniciando autenticação SSO para {username}@{system}")

        # Preparar payload
        payload = {
            'username': username,
            'password': password,
            'system': system
        }

        # Tentar chamar SSO com retry
        response_data = SsoService._chamar_sso_com_retry(payload)

        # Processar resposta
        sso_response = SsoService._parsear_resposta_sso(response_data)

        if not sso_response.get('success'):
            raise InvalidCredentialsException(username)

        if ENABLE_JWT_DEBUG:
            print(f"[OK] Autenticacao bem-sucedida para {username}")

        return sso_response

    @staticmethod
    def _chamar_sso_com_retry(payload: dict) -> dict:
        """
        Chama SSO com retry e backoff exponencial

        Args:
            payload: Dados para enviar

        Returns:
            Response data dict

        Raises:
            SsoException: Erro após todas as tentativas
        """
        tentativa = 0
        ultimo_erro = None

        while tentativa <= SSO_MAX_RETRIES:
            try:
                if ENABLE_JWT_DEBUG and tentativa > 0:
                    print(f"[INFO] Tentativa {tentativa + 1}/{SSO_MAX_RETRIES + 1}")

                response = SsoService._chamar_sso_uma_vez(payload)
                return response.json()

            except SsoTimeoutException as e:
                ultimo_erro = e
                if tentativa < SSO_MAX_RETRIES:
                    backoff = (SSO_RETRY_BACKOFF_MS / 1000) * (2 ** tentativa)
                    if ENABLE_JWT_DEBUG:
                        print(f"⏱️ Aguardando {backoff}s antes de retry...")
                    time.sleep(backoff)
                tentativa += 1

            except SsoException as e:
                # Não fazer retry em outros tipos de erro
                raise

        # Exaustou tentativas
        if ultimo_erro:
            raise ultimo_erro

        raise SsoException("Falha ao conectar com SSO")

    @staticmethod
    def _chamar_sso_uma_vez(payload: dict) -> requests.Response:
        """
        Uma única tentativa de chamar SSO (sem retry)

        Args:
            payload: Dados

        Returns:
            requests.Response

        Raises:
            SsoException: Erro da chamada
        """
        # Tentar endpoint principal
        endpoints_para_tentar = [SSO_LOGIN_ENDPOINT] + [
            ep for ep in SsoService.ENDPOINT_FALLBACKS
            if ep != SSO_LOGIN_ENDPOINT
        ]

        ultimo_erro = None

        for endpoint in endpoints_para_tentar:
            url = f"{SSO_BASE_URL}{endpoint}"

            try:
                if ENABLE_JWT_DEBUG:
                    print(f"🌐 POST {url}")

                response = requests.post(
                    url,
                    json=payload,
                    timeout=SSO_TIMEOUT_SECONDS,
                    headers={'Content-Type': 'application/json'}
                )

                # Se sucesso HTTP 200, retornar
                if response.status_code == 200:
                    if ENABLE_JWT_DEBUG:
                        print(f"[OK] SSO respondeu: HTTP 200")
                    return response

                # Se 401 Unauthorized, credenciais inválidas
                if response.status_code == 401:
                    if ENABLE_JWT_DEBUG:
                        print(f"[FAIL] SSO retornou HTTP 401 Unauthorized")
                    raise SsoException(
                        f"Senha ou Usuário Inválido",
                        status_code=401
                    )

                # Se erro específico de endpoint não encontrado, tentar próximo
                if response.status_code == 404:
                    if ENABLE_JWT_DEBUG:
                        print(f"[WARN] Endpoint nao encontrado (404), tentando proximo...")
                    ultimo_erro = SsoException(
                        f"Endpoint {endpoint} não encontrado",
                        status_code=404
                    )
                    continue

                # Outros erros HTTP
                raise SsoException(
                    f"SSO retornou HTTP {response.status_code}",
                    status_code=response.status_code
                )

            except requests.exceptions.Timeout:
                raise SsoTimeoutException(endpoint, SSO_TIMEOUT_SECONDS)

            except requests.exceptions.ConnectionError as e:
                ultimo_erro = SsoException(
                    f"Não foi possível conectar com SSO em {endpoint}: {str(e)}",
                    status_code=503,
                    cause=e
                )
                continue

            except requests.exceptions.RequestException as e:
                raise SsoException(
                    f"Erro ao chamar SSO: {str(e)}",
                    status_code=500,
                    cause=e
                )

        # Nenhum endpoint funcionou
        if ultimo_erro:
            raise ultimo_erro

        raise SsoException("Nenhum endpoint do SSO disponível")

    @staticmethod
    def _parsear_resposta_sso(response_data) -> dict:
        """
        Faz parsing flexível da resposta do SSO

        Suporta:
        - JWT bruto no body (começa com "eyJ")
        - JSON com "app-token-512"
        - JSON com "app-token"
        - JSON com "token"
        - JSON com "success" + "token"

        Args:
            response_data: dict ou string da resposta

        Returns:
            Dicionário parseado

        Raises:
            SsoParserException: Erro no parsing
        """
        try:
            # Se for string
            if isinstance(response_data, str):
                # JWT bruto?
                if response_data.startswith("eyJ"):
                    if ENABLE_JWT_DEBUG:
                        print(f"📋 Detectado JWT bruto na resposta")
                    return {
                        'success': True,
                        'token': response_data,
                        'raw_response': {'raw_jwt': response_data}
                    }

                # Tentar parsear como JSON
                try:
                    response_data = json.loads(response_data)
                except json.JSONDecodeError:
                    raise SsoParserException(
                        "Resposta não é JSON nem JWT válido",
                        raw_response=response_data
                    )

            # Agora deve ser dict
            if not isinstance(response_data, dict):
                raise SsoParserException(
                    f"Resposta deve ser dict ou string, recebido {type(response_data)}",
                    raw_response=str(response_data)
                )

            # Verificar sucesso - RIGOROSO: exigir campo success/code explícito
            # Suporta: campo "success" explícito, ou "code" == 1 (padrão Kyros SSO)
            is_success = False
            
            # Verificar campo "success" explícito
            if 'success' in response_data:
                is_success = response_data.get('success') is True
            # Verificar campo "code" padrão Kyros SSO (code=1 significa sucesso)
            elif 'code' in response_data:
                is_success = response_data.get('code') in (1, True, 'success')
            # Se nenhum campo de status, rejeitar (credenciais inválidas ou resposta malformada)
            else:
                return {
                    'success': False,
                    'message': "Resposta SSO não contém campo de status (success ou code)",
                    'raw_response': response_data
                }
            
            # Se não foi marcado como sucesso, retornar erro
            if not is_success:
                return {
                    'success': False,
                    'message': response_data.get('message', 'Autenticação falhou'),
                    'raw_response': response_data
                }

            # Extrair token (suporta vários nomes; app-token-512 é preferido)
            token_512 = response_data.get('app-token-512')
            app_token = response_data.get('app-token')
            user_token = response_data.get('user-token')
            sso_id = response_data.get('ssoId')
            tenant_id = str(response_data.get('tenantId', '')) or None

            token = token_512 or app_token or response_data.get('token') or response_data.get('jwt')

            if not token:
                raise SsoParserException(
                    "Nenhum token encontrado na resposta",
                    raw_response=response_data
                )

            if ENABLE_JWT_DEBUG:
                print(f"📋 Token extraído com sucesso da resposta (app-token-512={'sim' if token_512 else 'nao'})")

            # Extrair info do usuário se disponível
            user_info = None
            if 'user' in response_data:
                user_dict = response_data['user']
                user_info = {
                    'username': user_dict.get('username', 'unknown'),
                    'name': user_dict.get('name'),
                    'permissions': user_dict.get('permissions', [])
                }

            return {
                'success': True,
                'token': token,
                'app_token': app_token,
                'user_token': user_token,
                'sso_id': sso_id,
                'tenant_id': tenant_id,
                'user_info': user_info,
                'raw_response': response_data
            }

        except SsoParserException:
            raise
        except Exception as e:
            raise SsoParserException(
                f"Erro inesperado: {str(e)}",
                raw_response=str(response_data)
            )


# Instância singleton
sso_service = SsoService()
