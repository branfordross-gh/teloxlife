window.login = async (email, pw) => {
    const d = await api.login({ identifier: email, password: pw });
    state.token = d.access_token;
    localStorage.setItem('telox_token', d.access_token);
    await fetchCurrentUser();
};

window.signUp = async (data) => {
    await api.register(data);
    const isAdminView = state.user && isAdmin(state.user);
    if (isAdminView) {
        showToast('Member registered successfully!');
        closeModal();
        navigateTo('admin');
    } else {
        showToast('Registration successful! Please login.');
        showModal('login');
    }
};

window.logout = () => {
    showConfirmModal('Log Out', 'Are you sure?', async () => {
        try { await apiCall('/api/auth/logout', 'GET') } catch (e) { }
        state.token = null;
        state.user = null;
        localStorage.removeItem('telox_token');
        updateAuthUI();
        closeModal();
        navigateTo('dashboard');
        showToast('Logged out');
    });
};

window.sendAuthCode = async function() {
    const email = document.getElementById('auth-email').value;
    if (!email) return showToast('Please enter email first');
    try {
        await api.sendVerification(email, 'REGISTER');
        showToast('Verification code sent to your email');
    } catch (e) { showToast(e.message); }
};
