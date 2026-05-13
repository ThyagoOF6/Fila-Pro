#!/usr/bin/env python3
"""
Script de teste rápido para validar o sistema de autenticação de usuários
Executa requisições HTTP para os principais endpoints
"""

import requests
import json
import sys
from datetime import datetime

BASE_URL = "http://localhost:5000/api"

class TestRunner:
    def __init__(self):
        self.token = None
        self.usuario_id = None
        self.usuario_email = None
        self.testes_passados = 0
        self.testes_falhados = 0
    
    def print_header(self, titulo):
        print(f"\n{'='*60}")
        print(f"  {titulo}")
        print(f"{'='*60}")
    
    def print_teste(self, nome, resultado, detalhes=""):
        status = "✅ PASSOU" if resultado else "❌ FALHOU"
        print(f"\n{status}: {nome}")
        if detalhes:
            print(f"  Detalhes: {detalhes}")
        
        if resultado:
            self.testes_passados += 1
        else:
            self.testes_falhados += 1
    
    def test_registrar_usuario(self):
        """Teste 1: Registrar novo usuário"""
        self.print_header("TESTE 1: Registrar Novo Usuário")
        
        usuario_test = {
            "username": f"test_user_{datetime.now().timestamp()}",
            "email": f"test_{datetime.now().timestamp()}@example.com",
            "password": "Senha@12345"
        }
        
        try:
            response = requests.post(
                f"{BASE_URL}/users/registrar",
                json=usuario_test,
                timeout=5
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 201:
                dados = response.json()
                if 'token' in dados and 'usuario' in dados:
                    self.token = dados['token']
                    self.usuario_id = dados['usuario']['id']
                    self.usuario_email = dados['usuario']['email']
                    self.print_teste("Registro de usuário", True, f"Usuário ID: {self.usuario_id}")
                    return True
                else:
                    self.print_teste("Registro de usuário", False, "Resposta sem token ou usuario")
                    return False
            else:
                self.print_teste("Registro de usuário", False, response.json().get('erro', 'Erro desconhecido'))
                return False
        
        except Exception as e:
            self.print_teste("Registro de usuário", False, str(e))
            return False
    
    def test_obter_perfil(self):
        """Teste 3: Obter perfil do usuário autenticado"""
        self.print_header("TESTE 3: Obter Perfil do Usuário")
        
        if not self.token:
            self.print_teste("Obter perfil", False, "Sem token de autenticação")
            return False
        
        try:
            response = requests.get(
                f"{BASE_URL}/users/me",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=5
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                dados = response.json()
                self.print_teste("Obter perfil", True, f"Perfil do usuário: {dados.get('username')}")
                return True
            else:
                self.print_teste("Obter perfil", False, response.json().get('erro', 'Erro desconhecido'))
                return False
        
        except Exception as e:
            self.print_teste("Obter perfil", False, str(e))
            return False
    
    def test_posicao_fila(self):
        """Teste 4: Obter posição na fila"""
        self.print_header("TESTE 4: Obter Posição na Fila")
        
        if not self.token:
            self.print_teste("Posição na fila", False, "Sem token de autenticação")
            return False
        
        try:
            response = requests.get(
                f"{BASE_URL}/users/posicao-fila",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=5
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                dados = response.json()
                if dados.get('na_fila'):
                    self.print_teste("Posição na fila", True, f"Posição: {dados.get('posicao')}")
                else:
                    self.print_teste("Posição na fila", True, "Não está na fila (esperado)")
                return True
            else:
                self.print_teste("Posição na fila", False, response.json().get('erro', 'Erro desconhecido'))
                return False
        
        except Exception as e:
            self.print_teste("Posição na fila", False, str(e))
            return False
    
    def test_historico(self):
        """Teste 5: Obter histórico de uso"""
        self.print_header("TESTE 5: Obter Histórico de Uso")
        
        if not self.token:
            self.print_teste("Histórico", False, "Sem token de autenticação")
            return False
        
        try:
            response = requests.get(
                f"{BASE_URL}/users/historico",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=5
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                dados = response.json()
                self.print_teste("Histórico", True, f"Total de usos: {dados.get('total_usos')}")
                return True
            else:
                self.print_teste("Histórico", False, response.json().get('erro', 'Erro desconhecido'))
                return False
        
        except Exception as e:
            self.print_teste("Histórico", False, str(e))
            return False
    
    def test_logout(self):
        """Teste 6: Logout do usuário"""
        self.print_header("TESTE 6: Logout do Usuário")
        
        if not self.token:
            self.print_teste("Logout", False, "Sem token de autenticação")
            return False
        
        try:
            response = requests.post(
                f"{BASE_URL}/users/logout",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=5
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                self.print_teste("Logout", True, "Logout bem-sucedido")
                self.token = None
                return True
            else:
                self.print_teste("Logout", False, response.json().get('erro', 'Erro desconhecido'))
                return False
        
        except Exception as e:
            self.print_teste("Logout", False, str(e))
            return False
    
    def executar_todos_testes(self):
        """Executa a suite de testes"""
        print("\n" + "="*60)
        print("  🧪 SUITE DE TESTES - SISTEMA DE USUÁRIOS")
        print("="*60)
        print(f"URL Base: {BASE_URL}")
        print(f"Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Executar testes em sequência
        self.test_registrar_usuario()
        self.test_obter_perfil()
        self.test_posicao_fila()
        self.test_historico()
        # Não fazer logout agora para reutilizar o token em testes futuros
        # self.test_logout()
        
        # Resumo
        self.print_header("📊 RESUMO DOS TESTES")
        print(f"\n✅ Testes Passados: {self.testes_passados}")
        print(f"❌ Testes Falhados: {self.testes_falhados}")
        print(f"📈 Taxa de Sucesso: {(self.testes_passados / (self.testes_passados + self.testes_falhados) * 100):.1f}%")
        print(f"\n⏰ Finalizado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if self.testes_falhados == 0:
            print("\n🎉 TODOS OS TESTES PASSARAM!")
            return 0
        else:
            print(f"\n⚠️  {self.testes_falhados} teste(s) falharam")
            return 1

if __name__ == '__main__':
    print("\n🔍 Verificando conexão com servidor...")
    
    try:
        requests.get(f"{BASE_URL}/fila", timeout=2)
        print("✅ Servidor está respondendo\n")
    except:
        print("❌ Erro: Servidor não está respondendo em http://localhost:5000")
        print("   Certifique-se de que:")
        print("   1. O backend Flask está rodando")
        print("   2. Você executou: python app.py")
        print("   3. A porta 5000 está livre\n")
        sys.exit(1)
    
    runner = TestRunner()
    exit_code = runner.executar_todos_testes()
    sys.exit(exit_code)
