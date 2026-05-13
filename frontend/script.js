// ==================== AUTENTICAÇÃO ====================

function obterUsuario() {
    return authService.getUser();
}

async function realizarLogout() {
    encerrarNotificacoesTempoReal();
    await authService.logout();
    window.location.href = 'login.html';
}

async function verificarAutenticacao() {
    const autenticado = authService.isAuthenticated();
    console.log('[Dashboard] Verificação de autenticação:', autenticado ? 'SIM' : 'NAO');
    if (!autenticado) {
        console.log('[Dashboard] Não autenticado, redirecionando para login...');
        window.location.href = 'login.html';
        return false;
    }
    return true;
}

function criarHeadersAutenticados() {
    return authService.getAuthHeaders();
}

// ==================== UTILITÁRIOS ====================

function mostrarAbas(abaId, botao) {
    // Esconder todas as abas
    document.querySelectorAll('.aba').forEach(aba => {
        aba.classList.add('hidden');
    });

    // Remover classe active de todos os botões
    document.querySelectorAll('.menu-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    // Mostrar aba selecionada
    document.getElementById(abaId).classList.remove('hidden');

    // Adicionar classe active ao botão
    const alvo = botao || event?.target;
    if (alvo && alvo.classList) {
        alvo.classList.add('active');
    }

    // Carregar dados
    if (abaId === 'fila') atualizarFila();
    if (abaId === 'historico') atualizarHistorico();
}

function mostraNotificacao(mensagem, tipo = 'success') {
    mostraAlerta(mensagem, tipo);
}

function mostraResultado(mensagem, tipo = 'success') {
    mostraAlerta(mensagem, tipo);
}

function garantirContainerAlertas() {
    let container = document.getElementById('alerta-container');
    if (container) return container;

    container = document.createElement('div');
    container.id = 'alerta-container';
    container.className = 'alerta-container';
    container.setAttribute('aria-live', 'polite');
    document.body.appendChild(container);
    return container;
}

function normalizarTipoAlerta(tipo = 'info') {
    const t = String(tipo || '').toLowerCase();
    if (t === 'success') return 'success';
    if (t === 'warning' || t === 'warn') return 'warning';
    if (t === 'error' || t === 'danger') return 'error';
    return 'info';
}

function limparTextoAlerta(valor) {
    return String(valor || '').replace(/[✅❌⚠️ℹ️🔔🎯🔕🚪]+/g, '').trim();
}

function mostrarAlerta(mensagem, tipo = 'info', opcoes = {}) {
    const container = garantirContainerAlertas();
    const alerta = document.createElement('div');
    const tipoNormalizado = normalizarTipoAlerta(tipo);

    alerta.className = `alerta-toast ${tipoNormalizado}`;
    alerta.setAttribute('role', tipoNormalizado === 'error' ? 'alert' : 'status');

    const texto = document.createElement('p');
    texto.className = 'alerta-mensagem';
    texto.textContent = limparTextoAlerta(mensagem);
    alerta.appendChild(texto);

    if (typeof opcoes.onConfirmar === 'function') {
        const acoes = document.createElement('div');
        acoes.className = 'alerta-acoes';

        const confirmarBtn = document.createElement('button');
        confirmarBtn.type = 'button';
        confirmarBtn.className = 'alerta-btn confirmar';
        confirmarBtn.textContent = opcoes.textoConfirmar || 'Confirmar';
        confirmarBtn.addEventListener('click', () => {
            opcoes.onConfirmar();
            alerta.remove();
        });

        acoes.appendChild(confirmarBtn);
        alerta.appendChild(acoes);
    }

    container.appendChild(alerta);

    const duracao = Number(opcoes.duracaoMs || 5000);
    if (duracao > 0 && typeof opcoes.onConfirmar !== 'function') {
        setTimeout(() => alerta.remove(), duracao);
    }
}

function mostraAlerta(mensagem, tipo = 'info', opcoes = {}) {
    mostrarAlerta(mensagem, tipo, opcoes);
}

function atualizarStats(fila) {
    const total = fila.length;
    const aguardando = fila.filter(item => item.status !== 'em_uso').length;
    const emUso = fila.filter(item => item.status === 'em_uso').length;
    const agora = new Date().toLocaleTimeString('pt-BR');

    const totalEl = document.getElementById('stat-total');
    const aguardandoEl = document.getElementById('stat-aguardando');
    const emUsoEl = document.getElementById('stat-emuso');
    const updatedEl = document.getElementById('stat-updated');

    if (totalEl) totalEl.textContent = String(total);
    if (aguardandoEl) aguardandoEl.textContent = String(aguardando);
    if (emUsoEl) emUsoEl.textContent = String(emUso);
    if (updatedEl) updatedEl.textContent = agora;
}

function aplicarTema(tema) {
    const body = document.body;
    const btn = document.getElementById('btn-theme');
    if (!body) return;

    if (tema === 'light') {
        body.setAttribute('data-theme', 'light');
        if (btn) btn.textContent = '☀️ Light';
    } else {
        body.removeAttribute('data-theme');
        if (btn) btn.textContent = '🌙 Dark';
    }
}

function alternarTema() {
    const atual = localStorage.getItem('fila_theme') === 'light' ? 'light' : 'dark';
    const proximo = atual === 'light' ? 'dark' : 'light';
    localStorage.setItem('fila_theme', proximo);
    aplicarTema(proximo);
}

async function verificarSaude() {
    try {
        const res = await fetch(`${API_URL}/health`);
        document.getElementById('status-api').textContent = '✅ Conectado';
    } catch {
        document.getElementById('status-api').textContent = '❌ Desconectado';
    }
}

// ==================== FILA ====================

let API_URL = window.API_URL || '/api';
let canalNotificacoes = null;
let audioContext = null;
let somAtivado = false;
let ultimoEventoNotificado = null;
let ultimaPosicaoUsuario = null;
const PRIMEIRO_DA_FILA_URL = 'https://vivoit.service-now.com/now/nav/ui/classic/params/target/change_request.do%3Fsys_id%3D-1%26sysparm_query%3Dchg_model%3D007c4001c343101035ae3f52c1d3aeb2%5Etype%3Dnormal%5EEQ%26sysparm_use_polaris%3Dtrue';
const PRIMEIRO_DA_FILA_REDIRECT_KEY = 'primeiro_da_fila_redirect';
const CONFIRMACAO_PRIMEIRO_INTERVALO_MS = 20 * 60 * 1000;
const TIMEOUT_RESPOSTA_CONFIRMACAO_MS = 3 * 60 * 1000; // 3 minutos para responder
let intervaloConfirmacaoPrimeiro = null;
let timeoutConfirmacaoPrimeiro = null;
let intervaloTemporizadorConfirmacao = null;
let tempoRestanteConfirmacaoMs = TIMEOUT_RESPOSTA_CONFIRMACAO_MS;
let intervaloMonitorPrimeiro = null;
let foiRedirecionadoNessaSessao = false;
let aguardandoRespostaSeuTurno = false;
let acabouDeAceitarSeuTurno = false;

function normalizarIdentificadorUsuario(valor) {
    return String(valor || '').trim().toLowerCase();
}

function obterIdentificadorUsuarioLogado() {
    const usuario = authService.getUser() || {};
    const username = normalizarIdentificadorUsuario(usuario.username);
    if (username) return username;

    const email = normalizarIdentificadorUsuario(usuario.email);
    if (email) return email.split('@')[0];

    return normalizarIdentificadorUsuario(usuario.nome);
}

function itemPertenceAoUsuario(item, usuarioAtual) {
    const identificadoresItem = [
        normalizarIdentificadorUsuario(item?.nome),
        normalizarIdentificadorUsuario(item?.username),
        normalizarIdentificadorUsuario(item?.email).split('@')[0]
    ].filter(Boolean);

    return identificadoresItem.includes(usuarioAtual);
}

function obterIdentificadoresUsuarioLogado() {
    const usuario = authService.getUser() || {};
    const identificadores = [
        normalizarIdentificadorUsuario(usuario.username),
        normalizarIdentificadorUsuario(usuario.email).split('@')[0],
        normalizarIdentificadorUsuario(usuario.nome)
    ].filter(Boolean);

    return Array.from(new Set(identificadores));
}

function eventoSuaVezPertenceAoUsuarioLogado(evento) {
    if (!evento || evento.type !== 'sua_vez') return true;

    const payload = evento.payload || {};
    const usuarioLogado = obterIdentificadoresUsuarioLogado();
    if (!usuarioLogado.length) return false;

    const identificadoresEvento = [
        normalizarIdentificadorUsuario(payload.username),
        normalizarIdentificadorUsuario(payload.email).split('@')[0],
        normalizarIdentificadorUsuario(payload.nome),
        normalizarIdentificadorUsuario(payload.usuario)
    ].filter(Boolean);

    if (!identificadoresEvento.length) return false;

    return identificadoresEvento.some(identificador => usuarioLogado.includes(identificador));
}

function eventoFilaAtualizadaPertenceAoUsuarioLogado(evento) {
    if (!evento || evento.type !== 'fila_atualizada') return true;

    const payload = evento.payload || {};
    const usuarioLogado = obterIdentificadoresUsuarioLogado();
    if (!usuarioLogado.length) return false;

    const identificadoresEvento = [
        normalizarIdentificadorUsuario(payload.username),
        normalizarIdentificadorUsuario(payload.email).split('@')[0],
        normalizarIdentificadorUsuario(payload.nome)
    ].filter(Boolean);

    if (!identificadoresEvento.length) return false;

    return identificadoresEvento.some(identificador => usuarioLogado.includes(identificador));
}

async function validarSeSouPrimeiroDaFila() {
    try {
        const res = await fetch(`${API_URL}/fila`, {
            method: 'GET',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        if (!res.ok) return false;

        const fila = await res.json();
        if (!Array.isArray(fila) || fila.length === 0) return false;

        const usuarioAtual = obterIdentificadorUsuarioLogado();
        if (!usuarioAtual) return false;

        return itemPertenceAoUsuario(fila[0], usuarioAtual);
    } catch (err) {
        console.warn('[Notificacoes] Falha ao validar primeiro da fila:', err);
        return false;
    }
}

function tocarSinoConfirmacaoPrimeiro() {
    if (!somAtivado) return;
    inicializarAudioNotificacoes();
    if (!audioContext) return;

    const disparar = () => {
        const agora = audioContext.currentTime;
        const frequencias = [1046, 1318, 1046];

        frequencias.forEach((frequencia, indice) => {
            const osc = audioContext.createOscillator();
            const ganho = audioContext.createGain();

            osc.type = 'triangle';
            osc.frequency.value = frequencia;
            ganho.gain.setValueAtTime(0.0001, agora + indice * 0.2);
            ganho.gain.exponentialRampToValueAtTime(0.24, agora + indice * 0.2 + 0.04);
            ganho.gain.exponentialRampToValueAtTime(0.0001, agora + indice * 0.2 + 0.18);

            osc.connect(ganho);
            ganho.connect(audioContext.destination);
            osc.start(agora + indice * 0.2);
            osc.stop(agora + indice * 0.2 + 0.19);
        });
    };

    if (audioContext.state === 'suspended') {
        audioContext.resume().then(disparar).catch(() => {});
        return;
    }

    disparar();
}

function exibirConfirmacaoPrimeiroDaFila() {
    const modal = document.getElementById('confirmacao-primeiro-modal');
    if (!modal) return;

    tocarSinoConfirmacaoPrimeiro();
    modal.classList.remove('hidden');
    
    // Iniciar timeout de 3 minutos para resposta
    limparTimeoutConfirmacao(); // Limpar timeout anterior se existir
    tempoRestanteConfirmacaoMs = TIMEOUT_RESPOSTA_CONFIRMACAO_MS;
    
    // Iniciar intervalo para atualizar o temporizador a cada segundo
    intervaloTemporizadorConfirmacao = setInterval(() => {
        tempoRestanteConfirmacaoMs -= 1000;
        atualizarTemporizadorConfirmacao();
        
        if (tempoRestanteConfirmacaoMs <= 0) {
            clearInterval(intervaloTemporizadorConfirmacao);
            intervaloTemporizadorConfirmacao = null;
        }
    }, 1000);
    
    atualizarTemporizadorConfirmacao();
    
    // Iniciar timeout que chama a função quando expira
    timeoutConfirmacaoPrimeiro = setTimeout(() => {
        timeoutConfirmacaoPrimeiroExpirou();
    }, TIMEOUT_RESPOSTA_CONFIRMACAO_MS);
}

function esconderConfirmacaoPrimeiroDaFila() {
    const modal = document.getElementById('confirmacao-primeiro-modal');
    if (modal) {
        modal.classList.add('hidden');
    }
    limparTimeoutConfirmacao();
}

function limparTimeoutConfirmacao() {
    if (timeoutConfirmacaoPrimeiro) {
        clearTimeout(timeoutConfirmacaoPrimeiro);
        timeoutConfirmacaoPrimeiro = null;
    }
    if (intervaloTemporizadorConfirmacao) {
        clearInterval(intervaloTemporizadorConfirmacao);
        intervaloTemporizadorConfirmacao = null;
    }
    tempoRestanteConfirmacaoMs = TIMEOUT_RESPOSTA_CONFIRMACAO_MS;
}

function atualizarTemporizadorConfirmacao() {
    const temporizadorEl = document.getElementById('confirmacao-tempo-restante');
    if (!temporizadorEl) return;
    
    const totalSegundos = Math.max(0, Math.ceil(tempoRestanteConfirmacaoMs / 1000));
    const minutos = Math.floor(totalSegundos / 60);
    const segundos = totalSegundos % 60;
    temporizadorEl.textContent = `${minutos}:${segundos.toString().padStart(2, '0')}`;
}

async function timeoutConfirmacaoPrimeiroExpirou() {
    console.warn('[Confirmação] Tempo limite de 3 minutos expirou. Encerrando sessão...');
    esconderConfirmacaoPrimeiroDaFila();
    mostrarAlerta('⏰ Tempo limite de 3 minutos expirou. Sessão encerrada automaticamente.', 'warning');
    // Encerrar sessão e passar para próxima pessoa sem pedir confirmação
    await encerrarSessaoEPassarProxima({ pularConfirmacao: true, modoForcado: 'encerrar' });
}

function iniciarMonitorConfirmacaoPrimeiroDaFila() {
    if (intervaloConfirmacaoPrimeiro) return;

    intervaloConfirmacaoPrimeiro = setInterval(() => {
        exibirConfirmacaoPrimeiroDaFila();
    }, CONFIRMACAO_PRIMEIRO_INTERVALO_MS);
}

function pararMonitorConfirmacaoPrimeiroDaFila() {
    if (intervaloConfirmacaoPrimeiro) {
        clearInterval(intervaloConfirmacaoPrimeiro);
        intervaloConfirmacaoPrimeiro = null;
    }
    esconderConfirmacaoPrimeiroDaFila();
}

async function iniciarMonitorPrimeiroDaFila() {
    if (intervaloMonitorPrimeiro) return;

    // Monitor que verifica a cada 4 segundos se o usuário passou a ser primeiro
    intervaloMonitorPrimeiro = setInterval(async () => {
        try {
            const res = await fetch(`${API_URL}/fila`, {
                method: 'GET',
                headers: criarHeadersAutenticados(),
                credentials: 'include'
            });

            if (!res.ok) return;

            const fila = await res.json();
            if (!Array.isArray(fila) || fila.length === 0) return;

            const usuarioAtual = obterIdentificadorUsuarioLogado();
            if (!usuarioAtual) return;

            const primeiro = fila[0] || {};
            const ehPrimeiroDaFila = itemPertenceAoUsuario(primeiro, usuarioAtual);

            if (ehPrimeiroDaFila && !foiRedirecionadoNessaSessao) {
                foiRedirecionadoNessaSessao = true;
                window.open(PRIMEIRO_DA_FILA_URL, '_blank', 'noopener,noreferrer');
                console.log('[Monitor] Usuario agora é 1o lugar. Link de atendimento aberto em nova aba.');
            } else if (!ehPrimeiroDaFila && foiRedirecionadoNessaSessao) {
                // Reset se o usuário deixou de ser primeiro
                foiRedirecionadoNessaSessao = false;
            }
        } catch (err) {
            console.warn('[Monitor] Erro ao verificar posição:', err);
        }
    }, 4000);
}

function pararMonitorPrimeiroDaFila() {
    if (intervaloMonitorPrimeiro) {
        clearInterval(intervaloMonitorPrimeiro);
        intervaloMonitorPrimeiro = null;
    }
    foiRedirecionadoNessaSessao = false;
}

function exibirSeuTurnoModal() {
    const modal = document.getElementById('seu-turno-modal');
    if (!modal) return;
    aguardandoRespostaSeuTurno = true;
    modal.classList.remove('hidden');
}

function esconderSeuTurnoModal() {
    const modal = document.getElementById('seu-turno-modal');
    if (!modal) return;
    aguardandoRespostaSeuTurno = false;
    modal.classList.add('hidden');
}

async function aceitarSeuTurno() {
    aguardandoRespostaSeuTurno = false;
    acabouDeAceitarSeuTurno = true;
    esconderSeuTurnoModal();
    mostrarAlerta('✅ Abrindo o sistema para você usar. Uma nova aba será aberta.', 'success');
    window.open(PRIMEIRO_DA_FILA_URL, '_blank', 'noopener,noreferrer');
    console.log('[SeuTurno] Usuario aceitou usar a aplicacao.');
    
    // Resetar a flag após 2 segundos para permitir que o monitor normal de 20 minutos comece
    setTimeout(() => {
        acabouDeAceitarSeuTurno = false;
    }, 2000);
}

async function rejeitarSeuTurno() {
    aguardandoRespostaSeuTurno = false;
    acabouDeAceitarSeuTurno = false;
    esconderSeuTurnoModal();
    mostrarAlerta('⏳ Processando sua saída da fila...', 'info');
    
    try {
        const usuarioAtual = obterIdentificadorUsuarioLogado();
        const filaRes = await fetch(`${API_URL}/fila`, {
            method: 'GET',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        if (!filaRes.ok) {
            throw new Error(`HTTP ${filaRes.status} ao consultar fila`);
        }

        const filaAtual = await filaRes.json();
        const meuRegistro = (filaAtual || []).find(item => itemPertenceAoUsuario(item, usuarioAtual));

        if (!meuRegistro) {
            mostraNotificacao('ℹ️ Você não está mais na fila.', 'success');
            setTimeout(atualizarFila, 500);
            return;
        }

        const cancelarRes = await fetch(`${API_URL}/fila/cancelar/${meuRegistro.id}`, {
            method: 'DELETE',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        const cancelarContentType = (cancelarRes.headers.get('content-type') || '').toLowerCase();
        const cancelarDados = cancelarContentType.includes('application/json')
            ? await cancelarRes.json()
            : { erro: 'Resposta inválida da API' };

        if (!cancelarRes.ok) {
            mostraNotificacao(`❌ ${cancelarDados.erro || 'Não foi possível sair da fila'}`, 'error');
            return;
        }

        const proximaRes = await fetch(`${API_URL}/fila/proxima`, {
            method: 'POST',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        const proximaContentType = (proximaRes.headers.get('content-type') || '').toLowerCase();
        const proximaDados = proximaContentType.includes('application/json')
            ? await proximaRes.json()
            : { erro: 'Resposta inválida da API' };

        if (proximaRes.ok) {
            mostraNotificacao(`✅ Você saiu da fila. Próximo: ${proximaDados.usuario || 'usuário chamado'}.`, 'success');
        } else if (proximaRes.status === 400 && String(proximaDados.erro || '').toLowerCase().includes('vazia')) {
            mostraNotificacao('✅ Você saiu da fila. Não há próxima pessoa aguardando.', 'success');
        } else {
            mostraNotificacao('✅ Você saiu da fila.', 'success');
        }

        setTimeout(atualizarFila, 700);
    } catch (err) {
        console.error('[SeuTurno] Erro ao sair da fila:', err);
        mostraNotificacao('❌ Erro ao sair da fila', 'error');
    }
}

function confirmarContinuidadePrimeiroDaFila() {
    limparTimeoutConfirmacao();
    esconderConfirmacaoPrimeiroDaFila();
    mostrarAlerta('✅ Presença confirmada. Você continua com a vez atual.', 'success');
}

function negarContinuidadePrimeiroDaFila() {
    limparTimeoutConfirmacao();
    esconderConfirmacaoPrimeiroDaFila();
    encerrarSessaoEPassarProxima({ pularConfirmacao: true, modoForcado: 'encerrar' });
}

function obterMinhaPosicaoNaFila(fila) {
    const usuarioAtual = obterIdentificadorUsuarioLogado();
    if (!usuarioAtual || !Array.isArray(fila)) return null;

    const indice = fila.findIndex(item => itemPertenceAoUsuario(item, usuarioAtual));
    if (indice < 0) return null;

    const item = fila[indice] || {};
    const posicao = Number(item.posicao || (indice + 1));
    return Number.isFinite(posicao) ? posicao : (indice + 1);
}

function notificarMudancaPosicaoSeNecessario(fila) {
    const posicaoAtual = obterMinhaPosicaoNaFila(fila);

    if (posicaoAtual == null) {
        ultimaPosicaoUsuario = null;
        return;
    }

    if (ultimaPosicaoUsuario != null && posicaoAtual < ultimaPosicaoUsuario) {
        const mensagem = `Agora está na posição ${posicaoAtual}.`;
        mostrarModalNotificacao('Você subiu na fila!', mensagem, true);
        mostrarAlerta(`Você subiu na fila! ${mensagem}`, 'success');
        
        // Se passou a ser o primeiro (posição 1) e estava em segundo (posição 2)
        if (posicaoAtual === 1 && ultimaPosicaoUsuario === 2) {
            setTimeout(() => {
                exibirSeuTurnoModal();
            }, 500);
        }
    }

    ultimaPosicaoUsuario = posicaoAtual;
}

function tentarAbrirLinkPrimeiroDaFila(fila) {
    if (!Array.isArray(fila) || fila.length === 0) return;

    const usuarioAtual = obterIdentificadorUsuarioLogado();
    if (!usuarioAtual) return;

    const primeiro = fila[0] || {};
    const ehPrimeiroDaFila = itemPertenceAoUsuario(primeiro, usuarioAtual);
    
    // Não abrir o link se estamos aguardando resposta ao modal "seu turno"
    if (aguardandoRespostaSeuTurno) {
        return;
    }
    
    if (ehPrimeiroDaFila && !foiRedirecionadoNessaSessao) {
        foiRedirecionadoNessaSessao = true;
        window.open(PRIMEIRO_DA_FILA_URL, '_blank', 'noopener,noreferrer');
        console.log('[Fila] Usuario em 1o lugar. Link de atendimento aberto em nova aba.');
    }
}

function atualizarVisibilidadeEncerrarSessao(fila) {
    const botaoEncerrar = document.getElementById('btn-encerrar-sessao');
    if (!botaoEncerrar) return;

    const usuarioAtual = obterIdentificadorUsuarioLogado();
    const filaAtual = Array.isArray(fila) ? fila : [];
    const meuIndice = filaAtual.findIndex(item => itemPertenceAoUsuario(item, usuarioAtual));

    if (!usuarioAtual || meuIndice === -1) {
        botaoEncerrar.classList.add('hidden');
        botaoEncerrar.dataset.acaoFila = '';
        pararMonitorConfirmacaoPrimeiroDaFila();
        return;
    }

    const primeiroDaFila = meuIndice === 0;
    botaoEncerrar.classList.remove('hidden');

    if (primeiroDaFila) {
        botaoEncerrar.dataset.acaoFila = 'encerrar';
        botaoEncerrar.textContent = '✅ Encerrar Sessão e Passar para Próximo';
        // Não iniciar o monitor de confirmação se acabou de aceitar seu turno (evita flash do popup)
        if (!acabouDeAceitarSeuTurno) {
            iniciarMonitorConfirmacaoPrimeiroDaFila();
        }
    } else {
        botaoEncerrar.dataset.acaoFila = 'sair';
        botaoEncerrar.textContent = '🚪 Sair da Fila';
        pararMonitorConfirmacaoPrimeiroDaFila();
    }
}

async function encerrarSessaoEPassarProxima(opcoes = {}) {
    foiRedirecionadoNessaSessao = false;
    acabouDeAceitarSeuTurno = false;
    const botaoEncerrar = document.getElementById('btn-encerrar-sessao');
    const textoOriginal = botaoEncerrar ? botaoEncerrar.textContent : null;
    const modoAcao = opcoes.modoForcado || (botaoEncerrar?.dataset?.acaoFila === 'sair' ? 'sair' : 'encerrar');

    const mensagemConfirmacao = modoAcao === 'encerrar'
        ? 'Encerrar sua sessão e passar para a próxima pessoa da fila?'
        : 'Deseja sair da fila agora?';

    if (!opcoes.pularConfirmacao && !confirm(mensagemConfirmacao)) return;

    if (botaoEncerrar) {
        botaoEncerrar.disabled = true;
        botaoEncerrar.classList.add('is-loading');
        botaoEncerrar.textContent = modoAcao === 'encerrar' ? 'Encerrando...' : 'Saindo...';
    }

    try {
        const usuarioAtual = obterIdentificadorUsuarioLogado();
        const filaRes = await fetch(`${API_URL}/fila`, {
            method: 'GET',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        if (!filaRes.ok) {
            throw new Error(`HTTP ${filaRes.status} ao consultar fila`);
        }

        const filaAtual = await filaRes.json();
        const meuRegistro = (filaAtual || []).find(item => itemPertenceAoUsuario(item, usuarioAtual));

        if (!meuRegistro) {
            mostraNotificacao('ℹ️ Você não está mais na fila.', 'success');
            setTimeout(atualizarFila, 500);
            return;
        }

        const euEraPrimeiro = !!filaAtual[0] && filaAtual[0].id === meuRegistro.id;

        const cancelarRes = await fetch(`${API_URL}/fila/cancelar/${meuRegistro.id}`, {
            method: 'DELETE',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        const cancelarContentType = (cancelarRes.headers.get('content-type') || '').toLowerCase();
        const cancelarDados = cancelarContentType.includes('application/json')
            ? await cancelarRes.json()
            : { erro: 'Resposta inválida da API' };

        if (!cancelarRes.ok) {
            mostraNotificacao(`❌ ${cancelarDados.erro || 'Não foi possível encerrar a sessão'}`, 'error');
            return;
        }

        if (euEraPrimeiro && modoAcao === 'encerrar') {
            const proximaRes = await fetch(`${API_URL}/fila/proxima`, {
                method: 'POST',
                headers: criarHeadersAutenticados(),
                credentials: 'include'
            });

            const proximaContentType = (proximaRes.headers.get('content-type') || '').toLowerCase();
            const proximaDados = proximaContentType.includes('application/json')
                ? await proximaRes.json()
                : { erro: 'Resposta inválida da API' };

            if (proximaRes.ok) {
                mostraNotificacao(`✅ Sessão encerrada. Próximo: ${proximaDados.usuario || 'usuário chamado'}.`, 'success');
            } else if (proximaRes.status === 400 && String(proximaDados.erro || '').toLowerCase().includes('vazia')) {
                mostraNotificacao('✅ Sessão encerrada. Não há próxima pessoa aguardando.', 'success');
            } else {
                mostraNotificacao(`✅ Sessão encerrada. ${proximaDados.erro || 'Fila atualizada.'}`, 'success');
            }
        } else {
            mostraNotificacao('Você saiu da fila!', 'success');
        }

        setTimeout(atualizarFila, 700);
    } catch (err) {
        console.error('[Fila] Erro ao encerrar sessão:', err);
        mostraNotificacao('❌ Erro ao encerrar sessão', 'error');
    } finally {
        atualizarFila();
        if (botaoEncerrar) {
            botaoEncerrar.disabled = false;
            botaoEncerrar.classList.remove('is-loading');
            botaoEncerrar.textContent = textoOriginal || '✅ Encerrar Sessão e Passar para Próximo';
        }
    }
}

async function resolverApiUrlAtiva() {
    const candidatos = Array.isArray(window.API_CANDIDATES) && window.API_CANDIDATES.length
        ? window.API_CANDIDATES
        : [API_URL, '/api', 'http://127.0.0.1:5000/api', 'http://localhost:5000/api'];

    for (const candidato of candidatos) {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 2500);
            const res = await fetch(`${candidato}/health`, {
                method: 'GET',
                signal: controller.signal,
                credentials: 'include'
            });
            clearTimeout(timeoutId);

            if (res.ok) {
                API_URL = candidato;
                window.API_URL = candidato;
                console.log(`[API_RESOLVER] Endpoint ativo encontrado: ${candidato} (HTTP ${res.status})`);
                return true;
            }
            console.log(`[API_RESOLVER] ${candidato} retornou HTTP ${res.status}`);
        } catch (err) {
            console.log(`[API_RESOLVER] ${candidato} falhou:`, err.message);
        }
    }

    console.error('[API_RESOLVER] Nenhum endpoint de API encontrado. Usando fallback:', API_URL);
    return false;
}

function inicializarAudioNotificacoes() {
    if (audioContext) return;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    audioContext = new AudioCtx();
}

function atualizarEstadoBotaoSom() {
    const botao = document.getElementById('btn-ativar-som');
    if (!botao) return;

    botao.classList.toggle('ativo', somAtivado);
    botao.textContent = somAtivado ? '🔕 Desativar som' : '🔔 Ativar som';
}

async function ativarSomNotificacoes() {
    inicializarAudioNotificacoes();
    if (!audioContext) {
        mostraNotificacao('⚠️ Navegador não suporta áudio WebAudio', 'error');
        return;
    }

    try {
        if (audioContext.state === 'suspended') {
            await audioContext.resume();
        }
        somAtivado = true;
        atualizarEstadoBotaoSom();
        mostraNotificacao('✅ Som de notificações ativado', 'success');
    } catch (err) {
        console.error('[Notificacoes] Erro ao ativar som:', err);
        mostraNotificacao('❌ Não foi possível ativar o som', 'error');
    }
}

function desativarSomNotificacoes() {
    somAtivado = false;
    atualizarEstadoBotaoSom();
    mostraNotificacao('🔕 Som de notificações desativado', 'success');
}

async function alternarSomNotificacoes() {
    if (somAtivado) {
        desativarSomNotificacoes();
        return;
    }

    await ativarSomNotificacoes();
}

function tocarSino() {
    if (!somAtivado || !audioContext) return;

    const agora = audioContext.currentTime;
    const frequencias = [988, 1318, 988];

    frequencias.forEach((frequencia, indice) => {
        const osc = audioContext.createOscillator();
        const ganho = audioContext.createGain();

        osc.type = 'triangle';
        osc.frequency.value = frequencia;
        ganho.gain.setValueAtTime(0.0001, agora + indice * 0.18);
        ganho.gain.exponentialRampToValueAtTime(0.25, agora + indice * 0.18 + 0.03);
        ganho.gain.exponentialRampToValueAtTime(0.0001, agora + indice * 0.18 + 0.16);

        osc.connect(ganho);
        ganho.connect(audioContext.destination);
        osc.start(agora + indice * 0.18);
        osc.stop(agora + indice * 0.18 + 0.17);
    });
}

function mostrarModalNotificacao(titulo, mensagem, tocarSomAoAbrir = false) {
    const modal = document.getElementById('notificacao-modal');
    const elTitulo = document.getElementById('notificacao-modal-titulo');
    const elMensagem = document.getElementById('notificacao-modal-mensagem');
    if (!modal || !elTitulo || !elMensagem) return;

    elTitulo.textContent = titulo || 'Atualização da fila';
    elMensagem.textContent = mensagem || 'Você recebeu uma nova notificação.';
    modal.classList.remove('hidden');

    if (tocarSomAoAbrir) {
        tocarSino();
    }
}

function esconderModalNotificacao() {
    const modal = document.getElementById('notificacao-modal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

async function tratarEventoNotificacao(evento) {
    if (!evento || !evento.id) return;
    if (evento.id === ultimoEventoNotificado) return;

    ultimoEventoNotificado = evento.id;

    if (evento.type === 'sua_vez') {
        const ehMinhaVezPorPayload = eventoSuaVezPertenceAoUsuarioLogado(evento);
        const ehMinhaVez = ehMinhaVezPorPayload || await validarSeSouPrimeiroDaFila();

        if (!ehMinhaVez) {
            return;
        }
    }

    if (evento.type === 'fila_atualizada' && !eventoFilaAtualizadaPertenceAoUsuarioLogado(evento)) {
        return;
    }

    const titulo = evento.title || 'Notificação da fila';
    const mensagem = evento.message || 'Atualização recebida.';

    const deveTocarSom = evento.type === 'sua_vez';
    mostrarModalNotificacao(titulo, mensagem, deveTocarSom);
    mostraNotificacao(`🔔 ${titulo}`, 'success');

    if (deveTocarSom) {
        atualizarFila();
    }
}

function iniciarNotificacoesTempoReal() {
    const token = authService.getToken();
    if (!token) {
        console.warn('[Notificacoes] Token ausente, SSE não iniciado');
        return;
    }

    encerrarNotificacoesTempoReal();

    const streamUrl = `${API_URL}/notificacoes/stream?token=${encodeURIComponent(token)}`;
    canalNotificacoes = new EventSource(streamUrl);

    canalNotificacoes.addEventListener('connected', () => {
        console.log('[Notificacoes] SSE conectado');
    });

    canalNotificacoes.addEventListener('notification', (event) => {
        try {
            const dados = JSON.parse(event.data);
            tratarEventoNotificacao(dados);
        } catch (err) {
            console.error('[Notificacoes] Erro ao parsear evento:', err);
        }
    });

    canalNotificacoes.onerror = (err) => {
        console.warn('[Notificacoes] Canal SSE em reconexão...', err);
    };
}

function encerrarNotificacoesTempoReal() {
    if (canalNotificacoes) {
        canalNotificacoes.close();
        canalNotificacoes = null;
    }
}

window.addEventListener('beforeunload', () => {
    encerrarNotificacoesTempoReal();
    pararMonitorConfirmacaoPrimeiroDaFila();
    pararMonitorPrimeiroDaFila();
    esconderSeuTurnoModal();
});

async function atualizarFila() {
    try {
        const res = await fetch(`${API_URL}/fila`, { credentials: 'include' });
        
        if (!res.ok) {
            if (res.status === 401) {
                console.log('[Fila] Token inválido, redirecionando para login...');
                authService.logout();
                window.location.href = 'login.html';
                return;
            }
            throw new Error(`HTTP ${res.status}`);
        }
        
        const fila = await res.json();
        const container = document.getElementById('fila-container');
        const botaoAcaoFila = document.getElementById('btn-encerrar-sessao');

        if (fila.length === 0) {
            atualizarStats([]);
            ultimaPosicaoUsuario = null;
            foiRedirecionadoNessaSessao = false;
            acabouDeAceitarSeuTurno = false;
            if (botaoAcaoFila) {
                botaoAcaoFila.classList.add('hidden');
                botaoAcaoFila.dataset.acaoFila = '';
            }
            pararMonitorConfirmacaoPrimeiroDaFila();
            pararMonitorPrimeiroDaFila();
            esconderSeuTurnoModal();
            container.innerHTML = '<div class="loading">✅ Fila vazia!</div>';
            return;
        }

        container.innerHTML = fila.map((item, index) => {
            const username = item.email ? item.email.split('@')[0] : item.nome;
            const usandoAplicativo = index === 0;
            const classeStatus = usandoAplicativo ? 'em-uso' : '';
            const textoStatus = usandoAplicativo ? '🎯 USANDO APLICATIVO' : '⏳ AGUARDANDO';
            return `
            <div class="fila-item ${classeStatus}">
                <div class="fila-item-posicao">${item.posicao || '🎯'}</div>
                <div class="fila-item-info">
                    <h3>${item.nome}</h3>
                    <p>📧 ${username}</p>
                    <span class="fila-item-badge">${textoStatus}</span>
                </div>
            </div>
        `;
        }).join('');

        tentarAbrirLinkPrimeiroDaFila(fila);
        atualizarVisibilidadeEncerrarSessao(fila);
        iniciarMonitorPrimeiroDaFila();
        notificarMudancaPosicaoSeNecessario(fila);
        atualizarStats(fila);
        
        console.log('[Fila] Fila atualizada com sucesso');

    } catch (err) {
        console.error('[Fila] Erro:', err);
        const botaoAcaoFila = document.getElementById('btn-encerrar-sessao');
        if (botaoAcaoFila) {
            botaoAcaoFila.classList.add('hidden');
            botaoAcaoFila.dataset.acaoFila = '';
        }
        pararMonitorConfirmacaoPrimeiroDaFila();
        pararMonitorPrimeiroDaFila();
        esconderSeuTurnoModal();
        document.getElementById('fila-container').innerHTML = '<div class="loading">❌ Erro ao carregar fila</div>';
    }
}

async function entrarNaFilaComLogin() {
    const botaoEntrar = document.getElementById('btn-entrar-login');
    const textoOriginal = botaoEntrar ? botaoEntrar.textContent : null;

    if (botaoEntrar) {
        botaoEntrar.disabled = true;
        botaoEntrar.classList.add('is-loading');
        botaoEntrar.textContent = 'Entrando...';
    }

    try {
        const res = await fetch(`${API_URL}/fila/entrar-login`, {
            method: 'POST',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        const contentType = (res.headers.get('content-type') || '').toLowerCase();
        const dados = contentType.includes('application/json')
            ? await res.json()
            : { erro: 'Resposta invalida da API' };

        if (res.ok) {
            const mensagem = String(dados.mensagem || '');
            const jaEstaNaFila = mensagem.toLowerCase().includes('já está na fila') || mensagem.toLowerCase().includes('ja está na fila') || mensagem.toLowerCase().includes('ja esta na fila');

            if (jaEstaNaFila) {
                mostrarModalNotificacao('Você já está na fila', mensagem || 'Sua entrada já foi registrada anteriormente.');
                mostrarAlerta('Você já está na fila.', 'warning');
            } else {
                mostrarAlerta('Você entrou na fila!', 'success');
            }

            const sufixoPosicao = dados.posicao ? ` - Posição #${dados.posicao}` : '';
            mostraResultado(`✅ ${dados.mensagem || 'Entrada processada'}${sufixoPosicao}`, 'success');
            mostrarAbas('fila');
            setTimeout(atualizarFila, 700);
        } else {
            mostraResultado(`❌ ${dados.erro || 'Não foi possível entrar na fila'}`, 'error');
        }
    } catch (err) {
        console.error('[Fila] Erro ao entrar com login:', err);
        mostraResultado('❌ API indisponível no momento. Verifique se o backend está online.', 'error');
    } finally {
        if (botaoEntrar) {
            botaoEntrar.disabled = false;
            botaoEntrar.classList.remove('is-loading');
            botaoEntrar.textContent = textoOriginal || 'Entrar na Fila';
        }
    }
}

async function proximaPessoa() {
    if (!confirm('Chamar a próxima pessoa da fila?')) return;

    try {
        const res = await fetch(`${API_URL}/fila/proxima`, {
            method: 'POST',
            headers: criarHeadersAutenticados(),
            credentials: 'include'
        });

        const dados = await res.json();

        if (res.ok) {
            mostraNotificacao(
                `✅ ${dados.usuario} está sendo atendido agora!`,
                'success'
            );
            console.log(`[Fila] Próxima pessoa: ${dados.usuario}`);
            
            // Atualizar fila após 1 segundo
            setTimeout(atualizarFila, 1000);
        } else {
            if (res.status === 400 && dados.erro.includes('vazia')) {
                mostraNotificacao('⚠️ Fila vazia!', 'error');
            } else {
                mostraNotificacao(`❌ ${dados.erro}`, 'error');
            }
        }
    } catch (err) {
        console.error('[Fila] Erro ao chamar próxima:', err);
        mostraNotificacao('❌ Erro ao chamar próxima pessoa', 'error');
    }
}



function limparFila() {
    if (!confirm('⚠️ TEM CERTEZA? Isso irá CANCELAR TODOS da fila!')) return;

    fetch(`${API_URL}/fila/limpar`, {
        method: 'POST',
        headers: criarHeadersAutenticados(),
        credentials: 'include'
    })
    .then(res => res.json())
    .then(dados => {
        if (dados.cancelados > 0) {
            mostraNotificacao(
                `✅ Fila limpa! ${dados.cancelados} usuários cancelados.`,
                'success'
            );
            console.log(`[Fila] Fila limpa: ${dados.cancelados} cancelados`);
            atualizarFila();
        } else {
            mostraNotificacao('ℹ️ Fila já estava vazia', 'error');
        }
    })
    .catch(err => {
        console.error('[Fila] Erro ao limpar:', err);
        mostraNotificacao('❌ Erro ao limpar fila', 'error');
    });
}

// ==================== HISTÓRICO ====================

async function atualizarHistorico() {
    try {
        const res = await fetch(`${API_URL}/historico`, { credentials: 'include' });
        
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }
        
        const historico = await res.json();
        const historicoLimitado = historico.slice(0, 10);
        const container = document.getElementById('historico-container');

        if (historicoLimitado.length === 0) {
            container.innerHTML = '<div class="loading">ℹ️ Nenhum histórico encontrado</div>';
            return;
        }

        let html = `
            <table class="historico-table">
                <thead>
                    <tr>
                        <th>Nome</th>
                        <th>Início</th>
                        <th>Fim</th>
                        <th>Duração</th>
                    </tr>
                </thead>
                <tbody>
        `;

        historicoLimitado.forEach(item => {
            const dataInicio = item.inicio ? new Date(item.inicio).toLocaleString('pt-BR') : '-';
            const dataFim = item.fim ? new Date(item.fim).toLocaleString('pt-BR') : '-';
            
            html += `
                <tr>
                    <td>${item.nome}</td>
                    <td>${dataInicio}</td>
                    <td>${dataFim}</td>
                    <td>${item.duracao_minutos ? item.duracao_minutos + ' min' : '-'}</td>
                </tr>`;
        });

        html += `
                </tbody>
            </table>
        `;

        container.innerHTML = html;

    } catch (err) {
        console.error('Erro:', err);
        document.getElementById('historico-container').innerHTML = '<div class="loading">❌ Erro ao carregar histórico</div>';
    }
}

// ==================== EVENT LISTENERS ====================

document.addEventListener('DOMContentLoaded', async () => {
    console.log('[Dashboard] DOMContentLoaded - Inicializando...');

    const apiResolvido = await resolverApiUrlAtiva();
    console.log(`[Dashboard] API Resolvida: ${apiResolvido ? 'SIM' : 'NAO'}, URL: ${window.API_URL}`);

    // Verificar autenticação
    if (!authService.isAuthenticated()) {
        console.log('[Dashboard] Não autenticado, redirecionando...');
        window.location.href = 'login.html';
        return;
    }

    // Mostrar usuário logado
    const usuario = authService.getUser();
    const userDisplay = document.getElementById('usuario-logado');

    if (userDisplay) {
        if (usuario) {
            const nomeDisplay = usuario.nome || usuario.username || 'Usuário';
            userDisplay.textContent = `👤 ${nomeDisplay}`;
            console.log('[Dashboard] Bem-vindo, ' + nomeDisplay);
        } else {
            userDisplay.textContent = '👤 Usuário';
        }
    }

    verificarSaude();
    atualizarFila();
    iniciarNotificacoesTempoReal();

    const botaoSom = document.getElementById('btn-ativar-som');
    if (botaoSom) {
        botaoSom.addEventListener('click', alternarSomNotificacoes);
    }

    atualizarEstadoBotaoSom();

    const botaoTema = document.getElementById('btn-theme');
    if (botaoTema) {
        botaoTema.addEventListener('click', alternarTema);
    }

    aplicarTema(localStorage.getItem('fila_theme') || 'dark');

    const botaoFecharModal = document.getElementById('notificacao-modal-fechar');
    if (botaoFecharModal) {
        botaoFecharModal.addEventListener('click', esconderModalNotificacao);
    }

    const botaoEntrarLogin = document.getElementById('btn-entrar-login');
    if (botaoEntrarLogin) {
        botaoEntrarLogin.addEventListener('click', entrarNaFilaComLogin);
    }

    const botaoEncerrarSessao = document.getElementById('btn-encerrar-sessao');
    if (botaoEncerrarSessao) {
        botaoEncerrarSessao.addEventListener('click', encerrarSessaoEPassarProxima);
    }

    const botaoConfirmacaoSim = document.getElementById('confirmacao-primeiro-sim');
    if (botaoConfirmacaoSim) {
        botaoConfirmacaoSim.addEventListener('click', confirmarContinuidadePrimeiroDaFila);
    }

    const botaoConfirmacaoNao = document.getElementById('confirmacao-primeiro-nao');
    if (botaoConfirmacaoNao) {
        botaoConfirmacaoNao.addEventListener('click', negarContinuidadePrimeiroDaFila);
    }

    const botaoSeuTurnoSim = document.getElementById('seu-turno-sim');
    if (botaoSeuTurnoSim) {
        botaoSeuTurnoSim.addEventListener('click', aceitarSeuTurno);
    }

    const botaoSeuTurnoNao = document.getElementById('seu-turno-nao');
    if (botaoSeuTurnoNao) {
        botaoSeuTurnoNao.addEventListener('click', rejeitarSeuTurno);
    }

    // Atualizar fila a cada 30 segundos (apenas se estiver na aba de fila)
    setInterval(() => {
        const abaFila = document.getElementById('fila');
        if (abaFila && !abaFila.classList.contains('hidden')) {
            console.log('[Dashboard] Atualizando fila (auto-refresh)...');
            atualizarFila();
        }
    }, 30000);

    console.log('[Dashboard] Inicialização completa');
});
