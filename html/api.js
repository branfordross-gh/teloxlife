const apiBase = ''; // Relative path as it's served from the same domain

async function apiCall(endpoint, method = 'GET', data = null, token = localStorage.getItem('telox_token')) {
    const headers = {
        'Content-Type': 'application/json',
    };
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    const options = {
        method,
        headers,
    };

    if (data) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(`${apiBase}${endpoint}`, options);

    if (response.status === 401) {
        if (!endpoint.includes('/api/auth/login')) {
            localStorage.removeItem('telox_token');
            state.token = null;
            state.user = null;
        }
        throw new Error('Invalid credentials or session expired.');
    }

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `API Error: ${response.status}`);
    }

    return response.json();
}

// Specialized API methods for easier usage in UI modules
const api = {
    async login(credentials) {
        return apiCall('/api/auth/login', 'POST', credentials);
    },
    async getMe() {
        return apiCall('/api/auth/me');
    },
    async getWalletSummary() {
        return apiCall('/api/wallet/summary');
    },
    async getWalletTransactions() {
        return apiCall('/api/wallet/transactions');
    },
    async getTodayTransactions() {
        return apiCall('/api/wallet/today');
    },
    async requestPayout(amount) {
        return apiCall('/api/wallet/request-payout', 'POST', { amount });
    },
    async getSponsoredMembers() {
        return apiCall('/api/wallet/sponsored-members');
    },
    async getAdminRequestedPayouts() {
        return apiCall('/api/admin/requested-payouts');
    },
    async processPayout(payoutId, status) {
        return apiCall(`/api/admin/payouts/${payoutId}/process`, 'POST', { status });
    },
    async getAdminUsers(page = 1, per_page = 50, q = '') {
        const params = new URLSearchParams({page, per_page});
        if (q) params.set('q', q);
        const resp = await apiCall(`/api/admin/users?${params}`);
        if (resp && resp.data) { window._adminPag.users = resp; return resp.data; }
        return resp;
    },
    async getAdminOrders(page = 1, per_page = 50) {
        const resp = await apiCall(`/api/admin/orders?page=${page}&per_page=${per_page}`);
        if (resp && resp.data) { window._adminPag.orders = resp; return resp.data; }
        return resp;
    },
    async getAdminStats() {
        return apiCall('/api/admin/stats');
    },
    async getAuditLogs() {
        return apiCall('/api/admin/audit-logs');
    },
    async register(data) {
        return apiCall('/api/auth/register', 'POST', data);
    },
    async sendVerification(email, purpose) {
        return apiCall('/api/auth/send-verification', 'POST', { email, purpose });
    },
    async getProducts() {
        return apiCall('/api/products');
    },
    async getAdminNetworkTree() {
        return apiCall('/api/admin/network/tree', 'POST');
    },
    async updateAdminUser(userId, data) {
        return apiCall(`/api/admin/users/${userId}`, 'PATCH', data);
    },
    async freezeMember(userId) {
        return apiCall(`/api/admin/users/${userId}/freeze`, 'POST');
    },
    async unfreezeMember(userId) {
        return apiCall(`/api/admin/users/${userId}/unfreeze`, 'POST');
    },
    async updateAdminProduct(productId, data) {
        return apiCall(`/api/admin/products/${productId}`, 'POST', data);
    },
    async addAdminProduct(data) {
        return apiCall('/api/admin/products', 'POST', data);
    },
    async updateOrderStatus(orderId, status) {
        return apiCall(`/api/admin/orders/${orderId}`, 'POST', { status });
    },
    async getAdminOrderDetail(orderId) {
        return apiCall(`/api/admin/orders/${orderId}`);
    },
    async getAdminTransactions(txType, page = 1, per_page = 50) {
        const resp = await apiCall(`/api/admin/transactions?page=${page}&per_page=${per_page}`, 'POST', { tx_type: txType });
        if (resp && resp.data) { window._adminPag.transactions = resp; return resp.data; }
        return resp;
    },
    async updateAdminTransaction(txId, data) {
        return apiCall(`/api/admin/transactions/${txId}`, 'POST', data);
    },
    async updateUserPlacement(userId, parentId, position) {
        return apiCall(`/api/admin/users/${userId}/placement`, 'POST', { parent_id: parentId, position: position });
    },
    async getCurrentUser() {
        return apiCall('/api/auth/me');
    },
    async getAdminPayoutRequests() {
        return apiCall('/api/admin/requested-payouts');
    },
    async processPayoutRequest(reqId, status, notes) {
        return apiCall(`/api/admin/payouts/${reqId}/process`, 'POST', { status, notes });
    },
    async getNotifications() {
        return apiCall('/api/notifications');
    },
    async getUnreadCount() {
        return apiCall('/api/notifications/unread-count');
    },
    async markNotificationRead(id) {
        return apiCall(`/api/notifications/${id}/read`, 'POST');
    },
    async getAdminStatsFull() {
        return apiCall('/api/admin/stats/full');
    },
    async getDailySalesStats() {
        return apiCall('/api/admin/sales/daily');
    },
    async getAdminReports() {
        return apiCall('/api/admin/reports');
    },
    async getCoinAirdropSummary() {
        return apiCall('/api/admin/coin-airdrop-summary');
    },
    async adminAirdropCoins(email, amount, description) {
        return apiCall('/api/admin/coin-airdrop', 'POST', { email, amount: parseFloat(amount), description });
    },
    async processManualPayout(data) {
        return apiCall('/api/admin/manual-payout', 'POST', data);
    },
    // USDT Wallet methods
    async getUsdtInfo() {
        return apiCall('/api/wallet/usdt-info');
    },
    async usdtWithdraw(amount, toAddress) {
        return apiCall('/api/wallet/usdt-withdraw', 'POST', { amount, to_address: toAddress });
    },
    async usdtInternalPayout(amount, recipient) {
        return apiCall('/api/wallet/usdt-internal-payout', 'POST', { amount, recipient });
    },
    async adminGenerateUsdtWallet(memberId) {
        return apiCall(`/api/admin/generate-usdt-wallet/${memberId}`, 'POST', {});
    },
    async adminRejectWalletRequest(userId, reason) {
        return apiCall(`/api/admin/users/${userId}/reject-wallet`, 'POST', { reason });
    },
    async adminGetUsdtWithdrawals() {
        return apiCall('/api/admin/usdt-withdrawals');
    },
    async adminGetUsdtTransactions() {
        return apiCall('/api/admin/usdt-transactions');
    },
    async adminProcessUsdtWithdrawal(txId, action) {
        return apiCall(`/api/admin/usdt-withdrawals/${txId}/process`, 'POST', { action });
    },
    async getAdminHighRankers(page = 1, per_page = 25) {
        return apiCall(`/api/admin/high-rankers?page=${page}&per_page=${per_page}`);
    },
    // Email & Webmail APIs
    async requestEmailAddress(requestedAddress, reason = '') {
        return apiCall('/api/email/request', 'POST', { requested_address: requestedAddress, reason });
    },
    async getMyEmailRequests() {
        return apiCall('/api/email/requests/me');
    },
    async getMyEmailAccount() {
        return apiCall('/api/email/account');
    },
    async changeEmailPassword(currentPassword, newPassword) {
        return apiCall('/api/email/account/change-password', 'POST', { current_password: currentPassword, new_password: newPassword });
    },
    async adminListEmailRequests(status = null) {
        const query = status ? `?status=${status}` : '';
        return apiCall(`/api/admin/email/requests${query}`);
    },
    async adminReviewEmailRequest(requestId, status, adminNotes = '') {
        return apiCall(`/api/admin/email/requests/${requestId}`, 'PATCH', { status, admin_notes: adminNotes });
    },
    async adminListEmailAccounts() {
        return apiCall('/api/admin/email/accounts');
    },
    async adminUpdateEmailAccount(accountId, data) {
        return apiCall(`/api/admin/email/accounts/${accountId}`, 'PATCH', data);
    },
    async recoverPlaceholderEmail(oldEmail, teloxId, fullName, phone, newEmail) {
        return apiCall('/api/auth/recover-placeholder-email', 'POST', { old_email: oldEmail, telox_id: teloxId, full_name: fullName, phone, new_email: newEmail });
    },
    async confirmPlaceholderRecovery(teloxId, oldEmail, newEmail, code) {
        return apiCall('/api/auth/confirm-placeholder-recovery', 'POST', { telox_id: teloxId, old_email: oldEmail, new_email: newEmail, verification_code: code });
    }
};

window._adminPag = {};
window.api = api;
window.apiCall = apiCall;
