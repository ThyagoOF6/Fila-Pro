#!/usr/bin/env python3
"""
Testes de Segurança: Validação de Autenticação SSO
Garante que /api/auth/login rejeita credenciais inválidas
"""

import requests
import json
import sys
from datetime import datetime

# URL da API
BASE_URL = 'http://127.0.0.1:5000'

class TestadorSegurancaAuth:
    def __init__(self):
        self.testes_total = 0
        self.testes_passou = 0
        self.testes_falhou = 0

    def print_header(self, titulo):
        """Imprime header"""
        print("\n" + "="*70)
        print(f"  🔒 {titulo}")
        print("="*70)

    def print_teste(self, nome, passou, detalhes=""):
        """Imprime resultado do teste"""
        self.testes_total += 1
        if passou:
            self.testes_passou += 1
            print(f"  ✅ {nome}")
        else:
            self.testes_falhou += 1
            print(f"  ❌ {nome}")
        if detalhes:
            print(f"     → {detalhes}")

    def teste_credenciais_invalidas(self):
        """
        TESTE 1: Credenciais inválidas devem ser REJEITADAS com HTTP 401
        Garante que a validação do SSO está funcionando
        """
        self.print_header("TESTE 1: Rejeição de Credenciais Inválidas")

        credenciais_invalidas = [
            ("usuario_inexistente", "senha_qualquer"),
            ("admin", "senha_errada"),
            ("teste", "123456"),
            ("", "senha"),  # Sem usuário
            ("usuario", ""),  # Sem senha
        ]

        for username, password in credenciais_invalidas:
            try:
                response = requests.post(
                    f"{BASE_URL}/api/auth/login",
                    json={"username": username, "password": password},
                    timeout=5
                )

                # Esperado: HTTP 401 ou HTTP 400/503 (se SSO não disponível)
                # NUNCA deve ser HTTP 200 com token!
                if response.status_code == 200:
                    dados = response.json()
                    if 'token' in dados:
                        # FALHA CRÍTICA: Token gerado com credenciais inválidas!
                        self.print_teste(
                            f"Rejeitar {username}/{password}",
                            False,
                            f"CRÍTICO: Token gerado com credenciais inválidas! Status {response.status_code}"
                        )
                    else:
                        # Status 200 mas sem token (pode ser erro em dev)
                        self.print_teste(
                            f"Rejeitar {username}/{password}",
                            True,
                            f"Status {response.status_code} sem token (aceitável)"
                        )
                elif response.status_code in (400, 401, 503, 504):
                    # Esperado para credenciais inválidas ou SSO indisponível
                    self.print_teste(
                        f"Rejeitar {username}/{password}",
                        True,
                        f"Status {response.status_code}: {response.json().get('error', 'Erro')[:50]}"
                    )
                else:
                    self.print_teste(
                        f"Rejeitar {username}/{password}",
                        False,
                        f"Status inesperado {response.status_code}"
                    )

            except requests.exceptions.ConnectionError:
                self.print_teste(
                    f"Rejeitar {username}/{password}",
                    False,
                    "Erro de conexão: Backend não está rodando?"
                )
                return False
            except Exception as e:
                self.print_teste(
                    f"Rejeitar {username}/{password}",
                    False,
                    f"Erro: {str(e)}"
                )

    def teste_rate_limiting(self):
        """
        TESTE 2: Rate limiting deve bloquear após múltiplas tentativas
        Previne brute-force attacks
        """
        self.print_header("TESTE 2: Rate Limiting (Proteção contra Brute-Force)")

        username = "teste_rate_limit"
        password = "senhaerrada"

        tentativas = 0
        bloqueado = False

        for i in range(7):
            try:
                response = requests.post(
                    f"{BASE_URL}/api/auth/login",
                    json={"username": username, "password": password},
                    timeout=5
                )

                tentativas += 1
                if response.status_code == 429:
                    bloqueado = True
                    self.print_teste(
                        f"Rate limit após {tentativas} tentativas",
                        True,
                        f"HTTP 429 Too Many Requests"
                    )
                    break

            except Exception as e:
                self.print_teste(
                    f"Tentativa {i+1} de rate limit",
                    False,
                    f"Erro: {str(e)}"
                )

        if not bloqueado:
            self.print_teste(
                "Rate limit ativo",
                False,
                f"Não foi bloqueado após {tentativas} tentativas"
            )

    def teste_token_vazio(self):
        """
        TESTE 3: Resposta não deve gerar token se credenciais são inválidas
        Garante que o parsing SSO rejeita respostas sem sucesso explícito
        """
        self.print_header("TESTE 3: Validação de Token Vazio")

        try:
            response = requests.post(
                f"{BASE_URL}/api/auth/login",
                json={"username": "xyz", "password": "abc"},
                timeout=5
            )

            if response.status_code == 200:
                dados = response.json()
                tem_token = 'token' in dados and dados['token']
                tem_usuario = 'user' in dados

                # Se status 200, deve ter AMBOS token e usuario
                if not tem_token or not tem_usuario:
                    self.print_teste(
                        "Rejeitar resposta sem token",
                        True,
                        "Status 200 mas sem token/usuario completo"
                    )
                else:
                    self.print_teste(
                        "Validar estrutura de resposta",
                        False,
                        "Token foi gerado mas credenciais são inválidas!"
                    )
            else:
                # Esperado: erro
                self.print_teste(
                    "Rejeitar credenciais inválidas",
                    True,
                    f"Retornou HTTP {response.status_code}"
                )

        except Exception as e:
            self.print_teste(
                "Testar estrutura de resposta",
                False,
                f"Erro: {str(e)}"
            )

    def teste_endpoint_test_apenas_dev(self):
        """
        TESTE 4: /api/auth/login-test deve estar REMOVIDO em produção
        Se ainda existir, apenas deve funcionar em APP_ENV=development
        """
        self.print_header("TESTE 4: Endpoint de Teste Deve Estar Removido")

        try:
            response = requests.post(
                f"{BASE_URL}/api/auth/login-test",
                json={"username": "qualquer_um", "password": "qualquer_coisa"},
                timeout=5
            )

            if response.status_code == 404:
                self.print_teste(
                    "/api/auth/login-test removido",
                    True,
                    "Endpoint não encontrado (esperado em produção)"
                )
            elif response.status_code == 200:
                self.print_teste(
                    "/api/auth/login-test removido",
                    False,
                    "⚠️ Endpoint ainda existe! Remova em produção!"
                )
            else:
                self.print_teste(
                    "/api/auth/login-test status",
                    True,
                    f"HTTP {response.status_code} (pode ser dev)"
                )

        except requests.exceptions.ConnectionError:
            pass
        except Exception as e:
            self.print_teste(
                "/api/auth/login-test verificação",
                False,
                f"Erro: {str(e)}"
            )

    def executar_todos(self):
        """Executa todos os testes"""
        print("\n" + "="*70)
        print("  🔐 TESTES DE SEGURANÇA - AUTENTICAÇÃO SSO")
        print("="*70)
        print(f"  Base URL: {BASE_URL}")
        print(f"  Iniciado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        self.teste_credenciais_invalidas()
        self.teste_rate_limiting()
        self.teste_token_vazio()
        self.teste_endpoint_test_apenas_dev()

        # Resumo
        print("\n" + "="*70)
        print("  📊 RESUMO DOS TESTES DE SEGURANÇA")
        print("="*70)
        print(f"  Total: {self.testes_total}")
        print(f"  ✅ Passou: {self.testes_passou}")
        print(f"  ❌ Falhou: {self.testes_falhou}")
        taxa_sucesso = (self.testes_passou / self.testes_total * 100) if self.testes_total > 0 else 0
        print(f"  Taxa: {taxa_sucesso:.1f}%")
        print(f"  Finalizado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        if self.testes_falhou > 0:
            print("  ⚠️  FALHAS DETECTADAS! Revise os problemas acima.")
            return 1
        else:
            print("  ✅ TODOS OS TESTES PASSARAM!")
            return 0


if __name__ == '__main__':
    testador = TestadorSegurancaAuth()
    exit_code = testador.executar_todos()
    sys.exit(exit_code)
