import sqlite3
import json
import os
from pathlib import Path
from datetime import datetime
from flask import g

DB_PATH = str(Path(__file__).resolve().parent / 'filapro.db')

def init_audit_db():
    """Inicializa tabela de auditoria no SQLite."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''CREATE TABLE IF NOT EXISTS audit_logs (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         admin_id INTEGER,
                         acao TEXT NOT NULL,
                         recurso TEXT NOT NULL,
                         detalhes TEXT,
                         ip_address TEXT,
                         timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                         FOREIGN KEY(admin_id) REFERENCES admin_users(id))''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp DESC)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_admin ON audit_logs(admin_id)')
        
        conn.commit()
        cursor.close()
        conn.close()
        print('[OK] Tabela de auditoria criada no SQLite')
    except sqlite3.Error:
        raise

def registrar_auditoria(acao, recurso, detalhes=None, admin_id=None):
    """
    Registra uma ação para auditoria
    
    Exemplos:
    - registrar_auditoria('CRIAR', 'usuario', {'nome': 'João'})
    - registrar_auditoria('DELETAR', 'fila_item', {'fila_id': 5})
    """
    try:
        # Obter admin_id se não fornecido
        if admin_id is None:
            admin_id = g.get('admin_id', None)
        
        # Obter IP (se em contexto Flask)
        try:
            from flask import request
            ip_address = request.remote_addr
        except:
            ip_address = None
        
        # Converter detalhes para JSON
        if detalhes:
            detalhes = json.dumps(detalhes, ensure_ascii=False)
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''INSERT INTO audit_logs 
                                                 (admin_id, acao, recurso, detalhes, ip_address) 
                                                 VALUES (:admin_id, :acao, :recurso, :detalhes, :ip_address)''',
                                             {'admin_id': admin_id, 'acao': acao.upper(), 'recurso': recurso.upper(),
                                                'detalhes': detalhes, 'ip_address': ip_address})
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"[AUDIT] {acao} - {recurso}")
        
    except Exception as e:
        print(f"[ERRO] Erro ao registrar auditoria: {str(e)}")

def obter_logs_auditoria(limite=100, admin_id=None, acao=None, recurso=None):
    """Obtém logs de auditoria com filtros opcionais"""
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    query = 'SELECT * FROM audit_logs WHERE 1=1'
    params = {}
    
    if admin_id:
        query += ' AND admin_id = :admin_id'
        params['admin_id'] = admin_id
    
    if acao:
        query += ' AND acao = :acao'
        params['acao'] = acao.upper()
    
    if recurso:
        query += ' AND recurso = :recurso'
        params['recurso'] = recurso.upper()
    
    query += ' ORDER BY timestamp DESC'
    
    cursor.execute(query, params)
    
    logs = []
    for row in cursor.fetchall():
        logs.append({
            'id': row[0],
            'admin_id': row[1],
            'acao': row[2],
            'recurso': row[3],
            'detalhes': row[4],
            'ip_address': row[5],
            'timestamp': row[6]
        })
    
    cursor.close()
    conn.close()
    
    return logs[:limite]

def gerar_relatorio_auditoria(data_inicio=None, data_fim=None):
    """Gera relatório de auditoria"""
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    query = '''SELECT 
                   admin_id,
                   acao,
                   COUNT(*) as total,
                   MAX(timestamp) as ultima_acao
               FROM audit_logs
               WHERE 1=1 '''
    
    params = {}
    
    if data_inicio:
        query += ' AND timestamp >= :data_inicio'
        params['data_inicio'] = data_inicio
    
    if data_fim:
        query += ' AND timestamp <= :data_fim'
        params['data_fim'] = data_fim
    
    query += ' GROUP BY admin_id, acao ORDER BY ultima_acao DESC'
    
    cursor.execute(query, params)
    
    relatorio = []
    for row in cursor.fetchall():
        relatorio.append({
            'admin_id': row[0],
            'acao': row[1],
            'total': row[2],
            'ultima_acao': row[3]
        })
    
    cursor.close()
    conn.close()
    
    return relatorio

# ==================== ENDPOINTS DE AUDITORIA ====================

def registrar_endpoints_audit(app):
    """Registra endpoints de auditoria na app"""
    
    from auth_service import autenticacao_requerida
    
    @app.route('/api/audit/logs', methods=['GET'])
    @autenticacao_requerida
    def obter_logs():
        """Retorna logs de auditoria (apenas admin)"""
        
        limite = request.args.get('limite', 100, type=int)
        acao = request.args.get('acao', None)
        recurso = request.args.get('recurso', None)
        
        logs = obter_logs_auditoria(limite=limite, acao=acao, recurso=recurso)
        
        return jsonify({
            'total': len(logs),
            'logs': logs
        }), 200
    
    @app.route('/api/audit/relatorio', methods=['GET'])
    @autenticacao_requerida
    def relatorio():
        """Retorna relatório de auditoria"""
        
        data_inicio = request.args.get('data_inicio', None)
        data_fim = request.args.get('data_fim', None)
        
        relatorio_dados = gerar_relatorio_auditoria(data_inicio, data_fim)
        
        return jsonify({
            'relatorio': relatorio_dados,
            'gerado_em': datetime.now().isoformat()
        }), 200

# Importar jsonify e request quando necessário
from flask import jsonify, request
