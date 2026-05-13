"""
Exceções customizadas para autenticação e SSO
"""


class SsoException(Exception):
    """Erro ao chamar SSO externo"""
    def __init__(self, message: str, status_code: int = 500, cause: Exception = None):
        self.message = message
        self.status_code = status_code
        self.cause = cause
        super().__init__(message)

    def __str__(self):
        if self.cause:
            return f"{self.message} (Causa: {str(self.cause)})"
        return self.message


class SsoTimeoutException(SsoException):
    """Timeout ao chamar SSO"""
    def __init__(self, endpoint: str, timeout_seconds: int):
        message = f"Timeout ao conectar com SSO em {timeout_seconds}s: {endpoint}"
        super().__init__(message, status_code=504)


class InvalidCredentialsException(Exception):
    """Credenciais inválidas"""
    def __init__(self, username: str = None):
        message = "Credenciais inválidas"
        if username:
            message += f" para {username}"
        self.message = message
        super().__init__(message)


class UnauthorizedException(Exception):
    """Token inválido ou expirado"""
    def __init__(self, message: str = "Token inválido ou expirado"):
        self.message = message
        super().__init__(message)


class InvalidTokenException(UnauthorizedException):
    """Token não consegue ser decodificado"""
    def __init__(self, cause: str = None):
        message = "Token inválido"
        if cause:
            message += f": {cause}"
        super().__init__(message)


class ExpiredTokenException(UnauthorizedException):
    """Token expirado"""
    def __init__(self):
        super().__init__("Token expirado")


class SsoParserException(SsoException):
    """Erro ao fazer parsing da resposta do SSO"""
    def __init__(self, message: str, raw_response: str = None):
        self.raw_response = raw_response
        super().__init__(f"Erro ao processar resposta do SSO: {message}", status_code=502)


class MissingConfigException(Exception):
    """Configuração obrigatória não encontrada"""
    def __init__(self, config_key: str):
        message = f"Configuração obrigatória não encontrada: {config_key}"
        self.message = message
        super().__init__(message)
