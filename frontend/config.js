// Configuracao central da API para o frontend.
// Monta uma lista de candidatos e o app escolhe automaticamente o endpoint ativo.
const host = window.location.hostname || '';
const protocol = window.location.protocol || 'http:';

const candidatos = [];

if (host && protocol.startsWith('http')) {
	candidatos.push(`${protocol}//${host}:5000/api`);
}

candidatos.push('http://127.0.0.1:5000/api');
candidatos.push('http://localhost:5000/api');
candidatos.push('/api');

window.API_CANDIDATES = [...new Set(candidatos)];
window.API_URL = window.API_CANDIDATES[0];
