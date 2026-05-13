/**
 * AuthService - Serviço centralizado de autenticação
 * 
 * Responsabilidades:
 * - Login com SSO (chama POST /api/auth/login)
 * - Validação de token (chama GET /api/auth/validate)
 * - Obter informações do usuário (chama GET /api/auth/user)
 * - Logout (chama POST /api/auth/logout)
 * - Gerenciar JWT no localStorage
 * - Refresh token automático
 */

class AuthService {
    constructor(apiUrl = '/api') {
        this.apiUrl = apiUrl;
        this.tokenKey = 'auth_token';
        this.userKey = 'auth_user';
        this.tokenExpiryKey = 'auth_token_expiry';
        // Chaves para tokens SSO (Kyros WORKPLAYER)
        this.ssoTokenKey = 'sso_token';           // app-token-512
        this.ssoAppTokenKey = 'sso_app_token';    // app-token
        this.ssoUserTokenKey = 'sso_user_token';  // user-token
        this.ssoIdKey = 'sso_id';                 // ssoId
        this.tenantIdKey = 'tenant_id';           // tenantId
        this.refreshIntervalId = null;
        this.isLocalHost = ['localhost', '127.0.0.1'].includes(window.location.hostname);
    }

    async parseResponseBody(response) {
        const contentType = (response.headers.get('content-type') || '').toLowerCase();
        if (contentType.includes('application/json')) {
            return response.json();
        }

        const text = await response.text();
        return { message: text };
    }

    /**
     * Login com username e password
     * @param {string} username - Usuário
     * @param {string} password - Senha
     * @returns {Promise} Retorna {token, user} ou lança erro
     */
    async login(username, password) {
        try {
            const response = await fetch(`${this.apiUrl}/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({ username, password })
            });

            const data = await this.parseResponseBody(response);

            if (!response.ok) {
                throw new Error(data.message || data.error || `Erro ${response.status}: ${response.statusText}`);
            }

            // Armazenar token local e informações do usuário
            this.setToken(data.token);
            this.setUser(data.user);

            // Armazenar tokens SSO (Kyros WORKPLAYER) no localStorage
            this.setSsoTokens(data);

            // Iniciar refresh automático de token
            this.startTokenRefresh();

            return { token: data.token, user: data.user };
        } catch (error) {
            console.error('[AuthService] Erro ao fazer login:', error);
            throw error;
        }
    }

    /**
     * Valida se o token atual é válido
     * @returns {Promise<boolean>} true se válido, false caso contrário
     */
    async validateToken() {
        try {
            const token = this.getToken();
            if (!token) return false;

            const response = await fetch(`${this.apiUrl}/auth/validate`, {
                method: 'GET',
                headers: this.getAuthHeaders(),
                credentials: 'include'
            });

            if (response.ok) {
                const data = await response.json();
                return data.valid === true;
            }

            return false;
        } catch (error) {
            console.error('[AuthService] Erro ao validar token:', error);
            return false;
        }
    }

    /**
     * Obtém informações do usuário autenticado
     * @returns {Promise} Retorna objeto user ou null
     */
    async getUserInfo() {
        try {
            const response = await fetch(`${this.apiUrl}/auth/user`, {
                method: 'GET',
                headers: this.getAuthHeaders(),
                credentials: 'include'
            });

            if (!response.ok) {
                if (response.status === 401) {
                    this.logout();
                }
                return null;
            }

            return await response.json();
        } catch (error) {
            console.error('[AuthService] Erro ao obter informações do usuário:', error);
            return null;
        }
    }

    /**
     * Refresh do token (obtém novo token antes de expirar)
     * @returns {Promise<boolean>} true se refresh bem-sucedido
     */
    async refreshToken() {
        try {
            const response = await fetch(`${this.apiUrl}/auth/refresh`, {
                method: 'POST',
                headers: this.getAuthHeaders(),
                credentials: 'include'
            });

            if (!response.ok) {
                this.logout();
                return false;
            }

            const data = await response.json();
            this.setToken(data.token);
            return true;
        } catch (error) {
            console.error('[AuthService] Erro ao renovar token:', error);
            this.logout();
            return false;
        }
    }

    /**
     * Logout e limpeza de dados locais
     * @returns {Promise}
     */
    async logout() {
        try {
            // Tentar notificar backend
            await fetch(`${this.apiUrl}/auth/logout`, {
                method: 'POST',
                headers: this.getAuthHeaders(),
                credentials: 'include'
            }).catch(() => {}); // Ignorar erros de rede
        } finally {
            // Limpar dados locais
            this.clearAuth();
            this.stopTokenRefresh();
        }
    }

    /**
     * Verifica se usuário está autenticado
     * @returns {boolean} true se autenticado
     */
    isAuthenticated() {
        const token = this.getToken();
        return !!token && !this.isTokenExpired();
    }

    /**
     * Obtém o token JWT armazenado
     * @returns {string|null} Token ou null
     */
    getToken() {
        return localStorage.getItem(this.tokenKey);
    }

    /**
     * Armazena o token JWT
     * @param {string} token - Token JWT
     */
    setToken(token) {
        localStorage.setItem(this.tokenKey, token);
        // Calcular expiração (assinando que JWT expira em 8 horas por padrão)
        const expiryTime = Date.now() + (8 * 60 * 60 * 1000);
        localStorage.setItem(this.tokenExpiryKey, expiryTime.toString());
    }

    /**
     * Obtém informações do usuário do localStorage
     * @returns {Object|null} User info ou null
     */
    getUser() {
        const user = localStorage.getItem(this.userKey);
        return user ? JSON.parse(user) : null;
    }

    /**
     * Armazena informações do usuário
     * @param {Object} user - Informações do usuário
     */
    setUser(user) {
        localStorage.setItem(this.userKey, JSON.stringify(user));
    }

    /**
     * Verifica se token expirou
     * @returns {boolean} true se expirou
     */
    isTokenExpired() {
        const expiry = localStorage.getItem(this.tokenExpiryKey);
        if (!expiry) return true;

        // Considerar "expirado" 2 minutos antes do tempo real (margem de segurança)
        const margin = 2 * 60 * 1000;
        return Date.now() > (parseInt(expiry) - margin);
    }

    /**
     * Armazena todos os tokens SSO retornados pelo backend (Kyros WORKPLAYER)
     * @param {Object} data - Resposta do /api/auth/login
     */
    setSsoTokens(data) {
        if (data.sso_token) localStorage.setItem(this.ssoTokenKey, data.sso_token);
        if (data.sso_app_token) localStorage.setItem(this.ssoAppTokenKey, data.sso_app_token);
        if (data.sso_user_token) localStorage.setItem(this.ssoUserTokenKey, data.sso_user_token);
        if (data.sso_id) localStorage.setItem(this.ssoIdKey, data.sso_id);
        if (data.tenant_id) localStorage.setItem(this.tenantIdKey, data.tenant_id);
    }

    /**
     * Obtém o token SSO principal (app-token-512) armazenado
     * @returns {string|null}
     */
    getSsoToken() {
        return localStorage.getItem(this.ssoTokenKey);
    }

    /**
     * Obtém o user-token SSO armazenado
     * @returns {string|null}
     */
    getSsoUserToken() {
        return localStorage.getItem(this.ssoUserTokenKey);
    }

    /**
     * Limpa todos os dados de autenticação
     */
    clearAuth() {
        localStorage.removeItem(this.tokenKey);
        localStorage.removeItem(this.userKey);
        localStorage.removeItem(this.tokenExpiryKey);
        // Limpar tokens SSO
        localStorage.removeItem(this.ssoTokenKey);
        localStorage.removeItem(this.ssoAppTokenKey);
        localStorage.removeItem(this.ssoUserTokenKey);
        localStorage.removeItem(this.ssoIdKey);
        localStorage.removeItem(this.tenantIdKey);
    }

    /**
     * Obtém headers com Authorization Bearer
     * @returns {Object} Headers com token
     */
    getAuthHeaders() {
        const token = this.getToken();
        const headers = {
            'Content-Type': 'application/json',
            ...(token && { 'Authorization': `Bearer ${token}` })
        };
        if (token) {
            console.log('[AuthService] Token encontrado (primeiros 20 chars):', token.substring(0, 20) + '...');
        } else {
            console.warn('[AuthService] NENHUM TOKEN ENCONTRADO no localStorage!');
        }
        return headers;
    }

    /**
     * Inicia refresh automático de token (a cada 30 minutos)
     */
    startTokenRefresh() {
        // Limpar refresh anterior se existir
        this.stopTokenRefresh();

        // Refresh a cada 30 minutos
        this.refreshIntervalId = setInterval(() => {
            if (this.isAuthenticated()) {
                this.refreshToken();
            }
        }, 30 * 60 * 1000);

        console.log('[AuthService] Auto-refresh iniciado (a cada 30 min)');
    }

    /**
     * Para o refresh automático de token
     */
    stopTokenRefresh() {
        if (this.refreshIntervalId) {
            clearInterval(this.refreshIntervalId);
            this.refreshIntervalId = null;
            console.log('[AuthService] Auto-refresh parado');
        }
    }

    /**
     * Decodifica payload do JWT (sem validar assinatura)
     * @returns {Object|null} Payload decodificado ou null
     */
    decodeToken() {
        const token = this.getToken();
        if (!token) return null;

        try {
            const parts = token.split('.');
            if (parts.length !== 3) return null;

            const payload = parts[1];
            const decoded = JSON.parse(atob(payload));
            return decoded;
        } catch (error) {
            console.error('[AuthService] Erro ao decodificar token:', error);
            return null;
        }
    }

    /**
     * Obtém tempo restante do token em segundos
     * @returns {number} Segundos restantes ou 0 se expirado
     */
    getTokenRemainingTime() {
        const payload = this.decodeToken();
        if (!payload || !payload.exp) return 0;

        const remainingSeconds = Math.floor(payload.exp - (Date.now() / 1000));
        return Math.max(0, remainingSeconds);
    }
}

// Exportar instância singleton
const authService = new AuthService(window.API_URL || '/api');
