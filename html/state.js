window.state = {
    user: null,
    token: localStorage.getItem('telox_token'),
    currentView: 'dashboard',
    cart: JSON.parse(localStorage.getItem('telox_cart') || '[]'),
    currentLang: localStorage.getItem('telox_lang') || 'en',
    selectedProductId: null,
    apiBase: '',
    walletSummary: null
};

window.saveCart = () => localStorage.setItem('telox_cart', JSON.stringify(state.cart));
