window.navigateTo = (v) => {
    if (state.currentView === v) return;
    state.currentView = v;
    UI.requestUpdate();
};

const UI = {
    _pendingUpdate: null,
    _lastStateSnapshot: null,

    requestUpdate() {
        if (this._pendingUpdate) return;
        this._pendingUpdate = requestAnimationFrame(async () => {
            await this.performUpdate();
            this._pendingUpdate = null;
        });
    },

    async performUpdate() {
        const currentState = JSON.stringify({
            user: state.user ? state.user.email : null,
            view: state.currentView,
            lang: state.currentLang
        });

        if (this._lastStateSnapshot === currentState) {
            return;
        }
        this._lastStateSnapshot = currentState;

        updateAuthUI();

        document.querySelectorAll('.nav-item').forEach(i => {
            i.classList.toggle('active', i.dataset.target === state.currentView);
        });

        const hero = document.getElementById('intro-hero');
        if (hero) {
            // Hero should ONLY show if user is NOT logged in AND we are on the dashboard
            hero.style.display = (!state.user && state.currentView === 'dashboard') ? 'block' : 'none';
        }

        await renderView(state.currentView);
    }
};
window.UI = UI;

window.renderView = async (v = state.currentView) => {
    const root = document.getElementById('app-root');
    if (!root) return;

    if (state.lastRenderedView === v) return;
    state.lastRenderedView = v;

    root.innerHTML = '';
    const c = document.createElement('div');
    c.className = 'container';
    root.appendChild(c);

    try {
        switch (v) {
            case 'dashboard': await renderDashboard(c); break;
            case 'network': await renderNetwork(c); break;
            case 'store': await renderStore(c); break;
            case 'wallet': await renderWallet(c); break;
            case 'admin': await renderAdmin(c); break;
            case 'cart': await renderCart(c); break;
            case 'product-detail': await renderProductDetail(c); break;
            case 'webmail': await renderWebmail(c); break;
        }
    } catch (e) {
        console.error('Render error:', e);
    }
};

window.updateAuthUI = () => {
    console.log('Updating Auth UI. User:', state.user?.email, 'IsAdmin:', isAdmin(state.user));
    const b = document.getElementById('auth-btn');
    const pb = document.getElementById('profile-btn');
    const cb = document.getElementById('cart-btn');
    const navA = document.getElementById('nav-admin');
    const tbBtn = document.getElementById('toolbar-presentation-btn');
    const langSel = document.getElementById('lang-selector');

    const navW = document.getElementById('nav-webmail');

    if (b && pb) {
        if (state.user) {
            b.style.display = 'none';
            pb.style.display = 'flex';
            pb.onclick = showProfileModal;
            updateNotifBadge();
            if (cb) cb.style.display = 'flex';
            if (langSel) langSel.style.display = 'flex';
            if (navA) navA.style.display = isAdmin(state.user) ? 'flex' : 'none';
            if (navW) navW.style.display = (state.emailAccount && state.emailAccount.status === 'ACTIVE') ? 'flex' : 'none';
            if (tbBtn) tbBtn.style.display = (state.currentLang === 'ko' ? 'block' : 'none');
        } else {
            b.style.display = 'flex';
            pb.style.display = 'none';
            b.onclick = () => showModal('login');
            if (cb) cb.style.display = 'none';
            if (langSel) langSel.style.display = 'flex';
            if (navA) navA.style.display = 'none';
            if (navW) navW.style.display = 'none';
            if (tbBtn) tbBtn.style.display = 'none';
        }
    }
    updateCartBadge();
    const hero = document.getElementById('intro-hero');
    if (hero) {
        if (!state.user && state.currentView === 'dashboard') hero.style.display = 'block';
        else hero.style.display = 'none';
    }
};


window.updateHeroText = function() {
    const titleEl = document.getElementById('hero-title');
    const subtitleEl = document.getElementById('hero-subtitle');
    const loginBtn = document.getElementById('hero-login-btn');
    const posterBtn = document.getElementById('hero-poster-btn');
    const videoFrame = document.getElementById('hero-video');
    
    if (titleEl) titleEl.textContent = t('heroTitle');
    if (subtitleEl) subtitleEl.textContent = t('heroSubtitle');
    if (loginBtn) loginBtn.textContent = t('heroLoginBtn');
    if (posterBtn) {
        const lang = state.currentLang || 'en';
        const posterMap = { en: 'en', ko: 'ko', es: 'en', zh: 'en', ja: 'en', fr: 'en' };
        const posterLang = posterMap[lang] || 'en';
        posterBtn.innerHTML = '🖼️ ' + t('heroPoster');
        posterBtn.onclick = function() { window.open('/uploads/poster_' + posterLang + '.jpg', '_blank'); };
    }
    if (videoFrame) {
        const lang = state.currentLang || 'en';
        const videoIds = {
            en: 'wGgxNaiXLzk',
            ko: 'YxulqXXP5Eg',
            es: 'lHNOGH_FX-4',
            zh: 'eTVUMvVUZsg',
            ja: 'xjUTJUFBTDc',
            fr: 'wGgxNaiXLzk'
        };
        const vid = videoIds[lang] || videoIds.en;
        videoFrame.src = 'https://www.youtube.com/embed/' + vid;
    }
};


window.updateNavText = function() {
    var map = {
        "nav-label-dashboard": "navDashboard",
        "nav-label-network": "navNetwork",
        "nav-label-store": "navStore",
        "nav-label-wallet": "navWallet",
        "nav-label-admin": "navAdmin"
    };
    for (var id in map) {
        if (map.hasOwnProperty(id)) {
            var el = document.getElementById(id);
            if (el) el.textContent = t(map[id]);
        }
    }
};

window.setLanguage = function(lang) {
    state.currentLang = lang;
    localStorage.setItem('telox_lang', lang);
    closeLangDropdown();
    updateHeroText();
    updateNavText();
    if (state.user) {
        // Reload profile modal if open
    }
    navigateTo(state.currentView);
};

window.toggleLangDropdown = function() {
    const dd = document.getElementById('lang-dropdown');
    if (!dd) return;
    const isVisible = dd.style.display !== 'none';
    dd.style.display = isVisible ? 'none' : 'block';
    // Highlight current language
    const currentLang = state.currentLang || 'en';
    dd.querySelectorAll('.lang-option').forEach(el => {
        if (el.dataset.lang === currentLang) {
            el.style.background = 'rgba(212,175,55,0.15)';
            el.style.color = 'var(--accent-gold)';
        } else {
            el.style.background = 'transparent';
            el.style.color = 'var(--text-primary)';
        }
    });
};

window.closeLangDropdown = function() {
    const dd = document.getElementById('lang-dropdown');
    if (dd) dd.style.display = 'none';
};

// Close dropdown when clicking outside
document.addEventListener('click', function(e) {
    const ls = document.getElementById('lang-selector');
    const dd = document.getElementById('lang-dropdown');
    if (ls && dd && !ls.contains(e.target)) {
        dd.style.display = 'none';
    }
});
