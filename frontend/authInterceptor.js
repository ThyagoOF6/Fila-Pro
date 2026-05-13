/**
 * AuthInterceptor - Intercepta requisições fetch para adicionar JWT
 * 
 * Responsabilidades:
 * - Adicionar Authorization header automaticamente
 * - Tratar 401 (token inválido/expirado)
 * - Limpar session e redirecionar para login
 */

class FetchInterceptor {
    constructor() {
        this.originalFetch = window.fetch.bind(window);
        this.refreshInProgress = null;
        this.setupInterceptor();
    }

    setupInterceptor() {
        window.fetch = (...args) => {
            return this.interceptFetch(...args);
        };
    }

    async interceptFetch(url, options = {}) {
        const requestUrl = String(url || '');
        const method = String(options.method || 'GET').toUpperCase();
        const isAuthLogin = requestUrl.includes('/auth/login');
        const isAuthRefresh = requestUrl.includes('/auth/refresh');
        const isAuthValidate = requestUrl.includes('/auth/validate');
        const isHealthEndpoint = requestUrl.endsWith('/health') || requestUrl.includes('/api/health');
        const isPublicNoAuth = isAuthLogin || isAuthRefresh || isAuthValidate || isHealthEndpoint;

        // Adicionar headers de autenticacao apenas quando necessario
        const headers = options.headers || {};
        const authHeaders = isPublicNoAuth ? {} : authService.getAuthHeaders();
        
        // Mesclar headers (não sobrescrever Authorization se já existir)
        const mergedHeaders = {
            ...authHeaders,
            ...headers
        };

        // Evitar preflight desnecessario em requests sem body.
        if (['GET', 'HEAD', 'OPTIONS'].includes(method)) {
            delete mergedHeaders['Content-Type'];
        }

        if (isPublicNoAuth) {
            delete mergedHeaders['Authorization'];
        }

        options.headers = mergedHeaders;
        options.credentials = isPublicNoAuth ? (options.credentials || 'same-origin') : 'include';

        // Log da requisição (sem expor token completo)
        const authHeader = mergedHeaders['Authorization'];
        if (authHeader) {
            const tokenPreview = authHeader.substring(0, 30) + '...';
            console.log(`[Interceptor] ${method} ${requestUrl} com token: ${tokenPreview}`);
        } else if (!isPublicNoAuth) {
            console.warn(`[Interceptor] ${method} ${requestUrl} SEM TOKEN (deveria ter!)`);
        }

        try {
            let response = await this.originalFetch(url, options);

            // Se receber 401 (não autorizado)
            if (response.status === 401) {
                console.error(`[Interceptor] 401 recebido em ${method} ${requestUrl}`);
                // Para endpoints de auth, não tentar refresh recursivo.
                if (isAuthLogin || isAuthRefresh || isAuthValidate) {
                    console.error('[Interceptor] 401 em endpoint de auth, logout forçado');
                    authService.clearAuth();
                    window.location.href = 'login.html';
                    throw new Error('Não autenticado. Redirecionando para login...');
                }

                console.warn('[FetchInterceptor] Token inválido (401), tentando refresh...');

                // Tentar renovar o token (de-duplicado para evitar corridas e loops)
                if (!this.refreshInProgress) {
                    this.refreshInProgress = authService.refreshToken()
                        .finally(() => {
                            this.refreshInProgress = null;
                        });
                }

                const refreshed = await this.refreshInProgress;
                
                if (refreshed) {
                    // Requisição original com novo token
                    const newHeaders = {
                        ...options.headers,
                        ...authService.getAuthHeaders()
                    };
                    options.headers = newHeaders;
                    response = await this.originalFetch(url, options);
                } else {
                    // Falha ao renovar, fazer logout
                    console.error('[FetchInterceptor] Falha ao renovar token, redirecionando para login...');
                    authService.clearAuth();
                    window.location.href = 'login.html';
                    throw new Error('Session expired. Redirecting to login...');
                }
            }

            return response;
        } catch (error) {
            console.error('[FetchInterceptor] Erro na requisição:', error);
            throw error;
        }
    }
}

// Inicializar interceptor quando o DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        new FetchInterceptor();
    });
} else {
    new FetchInterceptor();
}
