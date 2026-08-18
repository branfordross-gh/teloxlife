// Application initialization and core UI logic
window.appBooted = false;

window.bootApp = async function () {
    if (window.appBooted) return;
    window.appBooted = true;
    console.log('App booting...');

    if (typeof window.updateHeroText === 'function') window.updateHeroText();
    if (typeof window.updateNavText === 'function') window.updateNavText();

    try {
        if (typeof window.initHeroAnimation === 'function') {
            window.initHeroAnimation();
        } else {
            console.warn('window.initHeroAnimation is not defined yet.');
        }
    } catch (e) {
        console.error('Failed to initialize hero animation:', e);
    }

    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', () => { navigateTo(item.dataset.target); });
    });

    await window.fetchCurrentUser();

    const urlParams = new URLSearchParams(window.location.search);
    const impersonateToken = urlParams.get('impersonate');
    if (impersonateToken) {
        state.token = impersonateToken;
        localStorage.setItem('telox_token', impersonateToken);
        await window.fetchCurrentUser();
        window.history.replaceState({}, document.title, window.location.pathname);
        state.lastRenderedView = null;
        navigateTo('dashboard');
    } else if (window.location.pathname === '/register' || urlParams.get('sponsor')) {
        showModal('register');
    } else if (state.user) {
        state.lastRenderedView = null;
        navigateTo('dashboard');
    } else {
        state.lastRenderedView = null;
        navigateTo('dashboard');
    }

    UI.requestUpdate();
};

// Run boot on load
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', window.bootApp);
} else {
    window.bootApp();
}

window.fetchCurrentUser = async function () {
    try {
        state.user = await api.getMe();
        try {
            state.emailAccount = await api.getMyEmailAccount();
        } catch (e) {
            state.emailAccount = null;
        }
    } catch (e) {
        state.user = null;
        state.token = null;
        state.emailAccount = null;
        localStorage.removeItem('telox_token');
    }
};

window.loginUser = async function (email, pw) {
    try {
        const d = await api.login({ identifier: email, password: pw });
        state.token = d.access_token;
        localStorage.setItem('telox_token', d.access_token);
        await fetchCurrentUser();
        closeModal();

        state.lastRenderedView = null; // Force re-render
        navigateTo('dashboard');
        UI.requestUpdate();
    } catch (e) {
        showToast(e.message, 'error');
    }
};

window.copyInvitationLink = function (username) {
    const link = window.location.origin + '?sponsor=' + encodeURIComponent(username);
    navigator.clipboard.writeText(link).then(() => {
        showToast(state.currentLang === 'ko' ? '초대 링크가 복사되었습니다!' : 'Invitation link copied to clipboard!', 'success');
    }).catch(err => {
        showToast(state.currentLang === 'ko' ? '복사 실패: ' + err : 'Failed to copy: ' + err, 'error');
    });
};

window.sendRegistrationCode = async function () {
    const emailInput = document.getElementById('auth-email');
    if (!emailInput || !emailInput.value) {
        showToast(state.currentLang === 'ko' ? '이메일을 먼저 입력해 주세요.' : 'Please enter your email address first.', 'error');
        return;
    }
    const email = emailInput.value.trim();
    try {
        await apiCall('/api/auth/send-verification', 'POST', { email: email, purpose: 'REGISTER' });
        showToast(state.currentLang === 'ko' ? '인증 코드가 이메일로 전송되었습니다!' : 'Verification code sent to your email!', 'success');
    } catch (e) {
        showToast(e.message, 'error');
    }
};

window.signUpUser = async function (data) {
    const registerBtn = document.getElementById('auth-register-btn');
    const originalBtnHtml = registerBtn ? registerBtn.innerHTML : '';
    const isKo = state.currentLang === 'ko';
    if (registerBtn) {
        registerBtn.disabled = true;
        registerBtn.style.cursor = 'not-allowed';
        registerBtn.style.opacity = '0.7';
        registerBtn.innerHTML = `<span class="spinner" style="display:inline-block; width: 14px; height: 14px; border-width: 2px; vertical-align: middle; margin-right: 8px;"></span>${isKo ? '등록 중... 데이터베이스 업데이트 중...' : 'Registering... Updating Database...'}`;
    }
    try {
        await api.register(data);
        const isLoggedIn = !!state.user;
        showToast(isLoggedIn ? 'Member registered successfully!' : 'Registration successful! Please login.', isLoggedIn ? 'success' : 'success');
        if (!isLoggedIn) showModal('login');
        else {
            closeModal();
            if (window.isAdmin && window.isAdmin(state.user)) {
                navigateTo('admin');
            } else {
                state.lastRenderedView = null;
                navigateTo('network');
            }
        }
    } catch (e) {
        showToast(e.message, 'error');
        if (registerBtn) {
            registerBtn.disabled = false;
            registerBtn.style.cursor = '';
            registerBtn.style.opacity = '';
            registerBtn.innerHTML = originalBtnHtml;
        }
    }
};

window.updateNotifBadge = async function () {
    if (!state.user) return;
    try {
        const d = await api.getUnreadCount();
        state.unreadCount = d.count;
        const badge = document.getElementById('notif-badge');
        if (badge) {
            if (d.count > 0) {
                badge.textContent = d.count;
                badge.style.display = 'flex';
            } else {
                badge.style.display = 'none';
            }
        }

        // Admin Notification Badge
        const adminBadge = document.getElementById('admin-notif-badge');
        if (adminBadge) {
            if (window.isAdmin && window.isAdmin(state.user)) {
                try {
                    const [payoutData, usersData, usdtData, ordersData] = await Promise.all([
                        api.getAdminPayoutRequests().catch(() => []),
                        api.getAdminUsers().catch(() => []),
                        api.adminGetUsdtWithdrawals ? api.adminGetUsdtWithdrawals().catch(() => []) : Promise.resolve([]),
                        api.getAdminOrders ? api.getAdminOrders().catch(() => []) : Promise.resolve([])
                    ]);

                    const pendingPayouts = Array.isArray(payoutData) ? payoutData.filter(r => r.status === 'PENDING').length : 0;
                    const pendingUsdt = Array.isArray(usdtData) ? usdtData.filter(w => w.status === 'pending').length : 0;
                    const pendingWallets = Array.isArray(usersData) ? usersData.filter(u => u.usdt_wallet_status === 'REQUESTED').length : 0;
                    const pendingOrders = Array.isArray(ordersData) ? ordersData.filter(o => o.status === 'PENDING').length : 0;

                    const totalPendingAdmin = pendingPayouts + pendingUsdt + pendingWallets + pendingOrders;
                    if (totalPendingAdmin > 0) {
                        adminBadge.textContent = totalPendingAdmin;
                        adminBadge.style.display = 'flex';
                    } else {
                        adminBadge.style.display = 'none';
                    }
                } catch (err) {
                    console.error('Admin badge check error:', err);
                }
            } else {
                adminBadge.style.display = 'none';
            }
        }
    } catch (e) { console.error('Notif badge error:', e); }
};

setInterval(updateNotifBadge, 60000);

window.showProfileModal = async function () {
    const m = document.getElementById('modal-container');
    const u = state.user;
    if (!u) return;

    // Fetch email requests
    try {
        state.emailRequests = await api.getMyEmailRequests();
    } catch (e) {
        state.emailRequests = [];
    }

    // Fetch email account
    try {
        state.emailAccount = await api.getMyEmailAccount();
    } catch (e) {
        state.emailAccount = null;
    }

    const isKo = state.currentLang === 'ko';

    // Determine the PDF file based on the language
    const lang = state.currentLang || 'en';
    const pdfMap = {
        'en': 'TeloXLifeBusinessPresentation_EN1.pdf',
        'ko': 'TeloXLifeBusinessPresentation_KO.pdf',
        'es': 'TeloXLifeBusinessPresentation_ES.pdf',
        'zh': 'https://docs.google.com/presentation/d/1vc0vdZGFmJ-FmIEUWxVQk8s7eN_s07Oz/edit?usp=sharing&ouid=107594956729622511416&rtpof=true&sd=true',
        'ja': 'TeloXLifeBusinessPresentation_JA.pdf',
        'fr': 'TeloXLifeBusinessPresentation_FR.pdf'
    };
    const pdfFileName = pdfMap[lang] || pdfMap['en'];
    window.openBusinessPresentation = function () {
        const l = (window.state && state.currentLang) || 'en';
        const pm = {
            'en': 'TeloXLifeBusinessPresentation_EN1.pdf',
            'ko': 'TeloXLifeBusinessPresentation_KO.pdf',
            'es': 'TeloXLifeBusinessPresentation_ES.pdf',
            'zh': 'https://docs.google.com/presentation/d/1vc0vdZGFmJ-FmIEUWxVQk8s7eN_s07Oz/edit?usp=sharing&ouid=107594956729622511416&rtpof=true&sd=true',
            'ja': 'TeloXLifeBusinessPresentation_JA.pdf',
            'fr': 'TeloXLifeBusinessPresentation_FR.pdf'
        };
        const pf = pm[l] || pm['en'];
        window.open(pf.indexOf('http') === 0 ? pf : '/uploads/' + pf, '_blank');
    };

    const unread = state.unreadCount || 0;
    const badgeHtml = unread > 0 ? `<div style="background:var(--accent-red); color:white; font-size:0.75rem; font-weight:bold; border-radius:50%; min-width:20px; height:20px; display:flex; align-items:center; justify-content:center; padding:0 4px; box-shadow:0 0 8px rgba(239,68,68,0.5);">${unread}</div>` : '';

    let emailSectionHtml = '';
    if (state.emailAccount && state.emailAccount.status === 'ACTIVE') {
        emailSectionHtml = `
        <div style="margin-bottom:20px; border:1px solid rgba(212,175,55,0.2); border-radius:8px; overflow:hidden;">
            <div onclick="this.nextElementSibling.style.display=this.nextElementSibling.style.display==='none'?'block':'none'; this.querySelector('.toggle-arrow').textContent=this.nextElementSibling.style.display==='none'?'▸':'▾'" style="padding:12px 15px; background:rgba(212,175,55,0.05); cursor:pointer; display:flex; align-items:center; gap:10px; user-select:none;">
                <span style="color:var(--accent-gold); font-size:0.8rem;">📬</span>
                <span style="font-size:0.9rem; font-weight:600; color:var(--accent-gold); flex:1;">${t('emailWebmailTitle')}</span>
                <span style="font-size:0.75rem; color:var(--accent-green);">✓ ${t('emailActive')}</span>
                <span class="toggle-arrow" style="color:var(--text-secondary); font-size:0.7rem;">▸</span>
            </div>
            <div style="display:none; padding:15px; text-align:left;">
                <div style="font-size:0.85rem; margin-bottom:10px;">
                    Email: <b style="color:var(--accent-gold);">${state.emailAccount.email_address}</b>
                </div>
                <div style="font-size:0.78rem; color:var(--text-secondary); margin-bottom:12px; line-height:1.5;">
                    ${t('emailWebmailDesc')}
                </div>
                <button class="btn-outline" style="width:100%; margin-bottom:12px; padding:8px; border-color:var(--accent-gold); color:var(--accent-gold); font-size:0.85rem;" onclick="closeModal(); navigateTo('webmail');">
                    ${t('emailOpenWebmail')}
                </button>
                <div style="border-top:1px solid var(--border-light); padding-top:12px;">
                    <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px; font-weight:500;">${t('emailChangePassword')}</div>
                    <div style="position:relative;">
                        <input type="password" id="webmail-current-pw" placeholder="${t('emailCurrentPassword')}" style="width:100%; padding:8px; padding-right:40px; margin-bottom:6px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.8rem;">
                        <button type="button" id="webmail-current-pw-peek" onclick="togglePasswordPeek('webmail-current-pw','webmail-current-pw-peek')" style="position:absolute; right:6px; top:6px; background:transparent; border:none; cursor:pointer; font-size:0.95rem; padding:4px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button>
                    </div>
                    <div style="position:relative;">
                        <input type="password" id="webmail-new-pw" placeholder="${t('emailNewPassword')}" style="width:100%; padding:8px; padding-right:40px; margin-bottom:8px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.8rem;">
                        <button type="button" id="webmail-new-pw-peek" onclick="togglePasswordPeek('webmail-new-pw','webmail-new-pw-peek')" style="position:absolute; right:6px; top:6px; background:transparent; border:none; cursor:pointer; font-size:0.95rem; padding:4px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button>
                    </div>
                    <button type="button" class="btn-primary" style="width:100%; padding:8px; font-size:0.8rem;" onclick="updateWebmailPassword()">${t('emailUpdate')}</button>
                </div>
            </div>
        </div>`;
    } else {
        const pendingReq = state.emailRequests && state.emailRequests.find(r => r.status === 'PENDING');
        if (pendingReq) {
            emailSectionHtml = `
            <div style="margin-bottom:20px; border:1px solid rgba(212,175,55,0.2); border-radius:8px; overflow:hidden;">
                <div style="padding:12px 15px; background:rgba(212,175,55,0.05); display:flex; align-items:center; gap:10px;">
                    <span style="color:var(--accent-gold); font-size:0.8rem;">📬</span>
                    <span style="font-size:0.9rem; font-weight:600; color:var(--accent-gold); flex:1;">${t('emailGetTitle')}</span>
                    <span style="font-size:0.75rem; color:#f59e0b;">⏳ ${t('emailPending')}</span>
                </div>
                <div style="padding:12px 15px; text-align:left;">
                    <div style="font-size:0.85rem; color:var(--text-secondary);">
                        ${t('emailPendingRequested')} <b style="color:var(--accent-gold);">${pendingReq.requested_address}@teloxlife.com</b>
                    </div>
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:6px;">
                        ${t('emailPendingReview')}
                    </div>
                </div>
            </div>`;
        } else {
            emailSectionHtml = `
            <div style="margin-bottom:20px; border:1px solid rgba(212,175,55,0.2); border-radius:8px; overflow:hidden;">
                <div onclick="this.nextElementSibling.style.display=this.nextElementSibling.style.display==='none'?'block':'none'; this.querySelector('.toggle-arrow').textContent=this.nextElementSibling.style.display==='none'?'▸':'▾'" style="padding:12px 15px; background:rgba(212,175,55,0.05); cursor:pointer; display:flex; align-items:center; gap:10px; user-select:none;">
                    <span style="color:var(--accent-gold); font-size:0.8rem;">📬</span>
                    <span style="font-size:0.9rem; font-weight:600; color:var(--accent-gold); flex:1;">${t('emailGetTitle')}</span>
                    <span class="toggle-arrow" style="color:var(--text-secondary); font-size:0.7rem;">▸</span>
                </div>
                <div style="display:none; padding:15px; text-align:left;">
                    <div style="font-size:0.82rem; color:var(--text-secondary); margin-bottom:12px; line-height:1.5;">
                        ${t('emailGetDesc')}
                    </div>
                    <div style="display:flex; align-items:center; gap:5px; margin-bottom:10px;">
                        <input type="text" id="req-email-prefix" placeholder="${t('emailChooseUsername')}" style="flex:1; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem;">
                        <span style="font-size:0.85rem; font-weight:bold; color:var(--text-secondary); white-space:nowrap;">@teloxlife.com</span>
                    </div>
                    <button type="button" class="btn-primary" style="width:100%; padding:10px;" onclick="submitEmailRequest()">${t('emailRequest')}</button>
                </div>
            </div>`;
        }
    }

    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="max-width:500px; max-height:90vh; overflow-y:auto; position:relative;">
            <button class="modal-close" style="position:absolute; top:10px; right:10px; z-index:10;" onclick="closeModal()">&times;</button>
            <h2>${isKo ? '내 프로필' : 'My Profile'}</h2>
            
            <!-- Invitation Link Copy Section -->
            <div style="margin-bottom:20px; padding:15px; background:rgba(212,175,55,0.05); border:1px solid rgba(212,175,55,0.2); border-radius:8px; text-align:center;">
                <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px; font-weight:600;">
                    ${isKo ? '🔗 내 추천인 가입 링크 (공유용)' : '🔗 My Sponsor Invitation Link (for sharing)'}
                </div>
                <button type="button" class="btn-primary" style="width:100%; display:flex; align-items:center; justify-content:center; gap:8px; font-size:0.85rem;" onclick="copyInvitationLink('${u.username || ''}')" ${!u.username ? 'disabled' : ''}>
                    <span>📋</span>
                    <span>${isKo ? '초대 링크 복사' : 'Copy Invitation Link'}</span>
                </button>
                ${!u.username ? `
                <div style="font-size:0.75rem; color:var(--accent-red); margin-top:8px; font-weight:600;">
                    ⚠️ ${isKo ? '초대 링크를 복사하려면 먼저 아래 사용자명 필드에서 사용자명을 설정하고 프로필을 저장해 주세요.' : 'Please set a username below first and save your profile to generate your invitation link.'}
                </div>` : ''}
            </div>

            <div style="margin-bottom:20px; text-align:center;">
                <div id="profile-avatar-container" style="width:80px; height:80px; margin:0 auto 10px; position:relative; display:flex; align-items:center; justify-content:center;">
                    <img id="profile-avatar-preview" src="${u.thumbnail_url || ''}" onerror="this.style.display='none'; document.getElementById('profile-avatar-fallback').style.display='flex';" style="width:80px; height:80px; border-radius:50%; object-fit:cover; border:2px solid var(--accent-gold); ${u.thumbnail_url ? '' : 'display:none;'}">
                    <div id="profile-avatar-fallback" style="width:80px; height:80px; background:var(--bg-tertiary); border-radius:50%; display:flex; align-items:center; justify-content:center; border:2px solid var(--accent-gold); color:var(--text-secondary); ${u.thumbnail_url ? 'display:none;' : ''}">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="40" height="40">
                            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                            <circle cx="12" cy="7" r="4"></circle>
                        </svg>
                    </div>
                </div>
                <div class="rank-badge">${u.rank}</div>
                <div style="margin-top:10px; font-weight:bold; font-size:1.1rem; display:flex; align-items:center; justify-content:center; gap:6px;">
                    <span>${u.email}</span>
                    ${u.email_verified
            ? `<span title="${t('emailLocked')}" style="color:var(--accent-green); cursor:pointer;">🔒</span>`
            : `<span title="Not Verified" style="color:var(--accent-red); cursor:pointer;">⚠️</span>`
        }
                </div>
                <div style="color:var(--accent-gold); font-family:monospace; margin-top:5px;">ID: ${u.telox_id}</div>
            </div>
            <button class="btn-outline" style="width:100%; margin-bottom:20px; border-color:var(--accent-gold); color:var(--accent-gold); display:flex; justify-content:center; align-items:center; gap:10px;" onclick="showNotifications()">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>
                ${isKo ? '알림 및 메시지' : 'Notifications & Messages'}
                ${badgeHtml}
            </button>

            <!-- Password Reset Button -->
            <button class="btn-outline" style="width:100%; margin-bottom:20px; border-color:var(--accent-gold); color:var(--accent-gold); display:flex; justify-content:center; align-items:center; gap:10px;" onclick="triggerProfilePasswordReset()">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
                ${t('passwordReset')}
            </button>

            <!-- Legitimate Personal Email Update Section -->
            ${!u.email_verified ? `
            <div style="margin-bottom:20px; padding:15px; border:1px solid rgba(212,175,55,0.2); border-radius:8px; background:rgba(212,175,55,0.02); text-align:left;">
                <h3 style="margin-top:0; margin-bottom:10px; font-size:0.9rem; color:var(--accent-gold);">${t('updateEmail')}</h3>
                <p style="font-size:0.75rem; color:var(--accent-red); margin-bottom:10px; line-height:1.4; font-weight:600;">
                    ${isKo ? '⚠️ 주의: 인증 완료 후, 이 이메일 주소는 귀하의 로그인 ID로 영구적으로 대체되며 시스템 내에서 고유해야 합니다.' : '⚠️ Notice: Once updated and verified, this email address will permanently replace your current email address as your login ID and must be unique in our system.'}
                </p>
                <div style="display:flex; gap:10px; margin-bottom:10px;">
                    <input type="email" id="profile-new-email" placeholder="${t('newEmail')}" style="flex:1; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem;">
                    <button type="button" class="btn-primary" style="padding:10px 15px; font-size:0.85rem;" onclick="sendEmailChangeCode()">${t('sendVerification')}</button>
                </div>
                <div id="email-change-code-section" style="display:none;">
                    <div style="display:flex; gap:10px;">
                        <input type="text" id="profile-email-code" placeholder="${t('verificationCode')}" style="flex:1; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem;">
                        <button type="button" class="btn-primary" style="padding:10px 15px; font-size:0.85rem; background:var(--accent-green);" onclick="verifyAndUpdateEmail()">${t('verifyAndUpdate')}</button>
                    </div>
                </div>
            </div>
            ` : ''}

            <!-- Proprietary TeloXLife Email Section -->
            ${emailSectionHtml}

            <!-- Username Section -->
            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '사용자명' : 'Username'}</label>
                ${(u.username_updates || 0) >= 1 ? `
                <div style="width:100%; padding:10px; border-radius:8px; border:1px solid rgba(212,175,55,0.3); background:rgba(212,175,55,0.05); color:var(--accent-gold); font-family:monospace; font-size:0.85rem; display:flex; align-items:center; gap:8px;">
                    <span>🔒</span>
                    <span>${u.username}</span>
                </div>
                <div style="font-size:0.72rem; color:var(--text-secondary); margin-top:6px; line-height:1.4;">
                    ${isKo ? '⚠️ 사용자명은 1회만 변경 가능하며, 이미 변경되었습니다.' : '⚠️ Username can only be updated once and has already been changed.'}
                </div>
                <input type="hidden" id="profile-username" value="${u.username}">
                ` : `
                <input type="text" id="profile-username" value="${u.username || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;" placeholder="4+ alphanumeric characters">
                <div style="font-size:0.7rem; color:var(--text-secondary); margin-top:4px;">
                    ${isKo ? '⚠️ 1회만 변경 가능: 영문/숫자/언더바(_) 조합 4자 이상' : '⚠️ One-time update: 4+ alphanumeric/underscore characters'}
                </div>
                `}
            </div>

            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '이름' : 'Full Name'}</label>
                <input type="text" id="profile-name" value="${u.full_name || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? 'USDT 지갑 (온체인)' : 'USDT Wallet (On-chain)'}</label>
                ${u.usdt_wallet_address && u.usdt_wallet_status === 'APPROVED' ? `
                <div style="width:100%; padding:10px; border-radius:8px; border:1px solid rgba(212,175,55,0.3); background:rgba(212,175,55,0.05); color:var(--accent-gold); font-family:monospace; font-size:0.82rem; word-break:break-all; display:flex; align-items:center; gap:8px;">
                    <span>🔒</span>
                    <span>${u.usdt_wallet_address}</span>
                </div>
                <div style="font-size:0.72rem; color:var(--text-secondary); margin-top:6px; line-height:1.4;">
                    ${isKo ? '⚠️ 이 주소는 TeloX에서 발급한 온체인 지갑입니다. 변경할 수 없습니다. 외부 지갑으로 출금하려면 USDT 온체인 출금 섹션을 이용하세요.' : '⚠️ This is your TeloX-issued on-chain wallet. It cannot be changed. To withdraw to an external wallet, use the USDT On-chain Withdraw section.'}
                </div>
                <input type="hidden" id="profile-usdt" value="${u.usdt_wallet_address}">
                ` : `
                <input type="text" id="profile-usdt" value="${u.usdt_wallet_address || ''}" maxlength="34" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;" placeholder="T...">
                <div style="font-size:0.7rem; color:var(--text-secondary); margin-top:4px;">${isKo ? 'TRC20 형식 – T로 시작, 34자' : 'TRC20 format – starts with T, 34 characters'}</div>
                `}
            </div>

            <!-- Address fields in Profile -->
            <div style="margin-top:20px; margin-bottom:10px; font-weight:bold; font-size:0.85rem; border-bottom:1px solid var(--border-light); padding-bottom:5px; color:var(--accent-gold); text-align:left;">${t('addressSection')}</div>
            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('street')}</label>
                <input type="text" id="profile-street" value="${u.street || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('street2')}</label>
                <input type="text" id="profile-street2" value="${u.street2 || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin-bottom:15px; text-align:left;">
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('city')}</label>
                    <input type="text" id="profile-city" value="${u.city || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('stateProv')}</label>
                    <input type="text" id="profile-state" value="${u.state || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
            </div>
            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin-bottom:15px; text-align:left;">
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('zipCode')}</label>
                    <input type="text" id="profile-zip" value="${u.zip_code || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('country')}</label>
                    <input type="text" id="profile-country" value="${u.country || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
            </div>
            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('phoneNumber')}</label>
                <input type="text" id="profile-phone" value="${u.phone || ''}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>

            <div style="margin-bottom:15px; text-align:left;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '프로필 사진' : 'Profile Picture'}</label>
                <div style="display:flex; gap:10px; align-items:center;">
                    <button class="btn-outline" style="padding:10px; font-size:0.85rem; flex:1; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="document.getElementById('profile-thumbnail-file').click()">
                        📷 ${isKo ? '사진 촬영 / 업로드' : 'Take Photo / Upload'}
                    </button>
                    <input type="file" id="profile-thumbnail-file" accept="image/*" style="display:none;" onchange="uploadProfilePicture(event)">
                    <input type="hidden" id="profile-thumbnail" value="${u.thumbnail_url || ''}">
                </div>
                <div id="profile-upload-status" style="font-size:0.75rem; margin-top:5px; color:var(--accent-gold); text-align:center;"></div>
            </div>
            <button class="btn-primary" style="width:100%; margin-bottom:15px; padding:12px;" onclick="updateProfile()">${isKo ? '프로필 저장' : 'Save Profile'}</button>
            <div style="margin-bottom:20px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '언어 설정' : 'Language'}</label>
                <div style="display:grid; grid-template-columns: repeat(1, 1fr); gap:8px;">
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'en' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('en')"><span style="font-size:1.2rem;">🇺🇸</span> English</button>
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'zh' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('zh')"><span style="font-size:1.2rem;">🇨🇳</span> 中文</button>
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'es' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('es')"><span style="font-size:1.2rem;">🇪🇸</span> Español</button>
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'fr' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('fr')"><span style="font-size:1.2rem;">🇫🇷</span> Français</button>
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'ja' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('ja')"><span style="font-size:1.2rem;">🇯🇵</span> 日本語</button>
                    <button class="btn-outline" style="padding:9px 12px; text-align:left; display:flex; align-items:center; gap:8px; font-size:0.85rem; ${state.currentLang === 'ko' ? 'border-color:var(--accent-gold); color:var(--accent-gold);' : ''}" onclick="updateLanguage('ko')"><span style="font-size:1.2rem;">🇰🇷</span> 한국어</button>
                </div>
            </div>
            <button class="btn-outline" style="width:100%; margin-bottom:20px; border-color:var(--accent-gold); color:var(--accent-gold); display:flex; justify-content:center; align-items:center; gap:10px;" onclick="openBusinessPresentation()">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
                ${t('businessPresentation')}
            </button>
            <button class="btn-outline" style="width:100%; padding:12px; color:#ef4444; border-color:rgba(239,68,68,0.3);" onclick="logout()">${isKo ? '로그아웃' : 'Logout'}</button>
        </div>
    </div>`;
    m.classList.remove('hidden');

    // Attach email helpers
    window.submitEmailRequest = async function () {
        const prefix = document.getElementById('req-email-prefix').value.trim();
        const reasonEl = document.getElementById('req-email-reason');
        const reason = reasonEl ? reasonEl.value.trim() : '';
        if (!prefix) return showToast('Please enter requested email prefix', 'error');
        try {
            await api.requestEmailAddress(prefix, reason);
            showToast('Email request submitted successfully!', 'success');
            await showProfileModal();
        } catch (e) {
            showToast(e.message, 'error');
        }
    };

    window.updateWebmailPassword = async function () {
        const currentPw = document.getElementById('webmail-current-pw').value;
        const newPw = document.getElementById('webmail-new-pw').value;
        if (!currentPw || !newPw) return showToast('Both passwords are required', 'error');
        try {
            await api.changeEmailPassword(currentPw, newPw);
            showToast('Webmail password updated successfully!', 'success');
            document.getElementById('webmail-current-pw').value = '';
        } catch (e) {
            showToast(e.message, 'error');
        }
    };
};

window.triggerProfilePasswordReset = async function () {
    const email = state.user.email;
    const isKo = state.currentLang === 'ko';

    const title = isKo ? '비밀번호 재설정 확인' : 'Confirm Password Reset';
    const msg = isKo
        ? `등록된 이메일(${email})로 비밀번호 재설정 코드를 전송하시겠습니까? 이메일이 잘못되었거나 변경해야 하는 경우, 취소를 누르고 이메일을 먼저 
데이트해 주세요.`
        : `Are you sure you want to send a password reset code to your registered email: ${email}? If your email is invalid or fake, please click Cancel and update it first.`;

    showConfirmModal(title, msg, async () => {
        try {
            await apiCall('/api/auth/request-password-reset', 'POST', { email: email, purpose: 'RESET' });
            showToast(t('resetCodeSent') || (isKo ? '비밀번호 재설정 코드가 발송되었습니다.' : 'Reset code sent.'));
            showModal('reset', 'email=' + encodeURIComponent(email));
        } catch (err) {
            showToast(err.message, 'error');
        }
    });
};

window.sendEmailChangeCode = async function () {
    const newEmail = document.getElementById('profile-new-email').value;
    if (!newEmail) return showToast('Please enter a valid email address');
    try {
        await apiCall('/api/auth/send-verification', 'POST', { email: newEmail, purpose: 'EMAIL_CHANGE' });
        showToast(t('resetCodeSent'));
        document.getElementById('email-change-code-section').style.display = 'block';
    } catch (e) { showToast(e.message); }
};

window.verifyAndUpdateEmail = async function () {
    const newEmail = document.getElementById('profile-new-email').value;
    const code = document.getElementById('profile-email-code').value;
    const isKo = state.currentLang === 'ko';
    if (!newEmail || !code) return showToast('Email and code are required');
    try {
        const d = await apiCall('/api/auth/change-email', 'POST', { new_email: newEmail, verification_code: code });
        showToast(t('emailChangeSuccess'));
        state.token = d.new_token;
        localStorage.setItem('telox_token', d.new_token);
        await fetchCurrentUser();
        showProfileModal();
        UI.requestUpdate();

        // Ask user if they want to reset their password now
        const confirmTitle = isKo ? '비밀번호 재설정?' : 'Reset Password?';
        const confirmMsg = isKo
            ? '이메일이 성공적으로 변경 및 인증되었습니다! 지금 비밀번호 재설정을 진행하시겠습니까?'
            : 'Your email has been successfully updated and verified! Would you like to proceed with resetting your password now?';

        setTimeout(() => {
            showConfirmModal(confirmTitle, confirmMsg, async () => {
                try {
                    const currentEmail = state.user.email;
                    await apiCall('/api/auth/request-password-reset', 'POST', { email: currentEmail, purpose: 'RESET' });
                    showToast(t('resetCodeSent') || (isKo ? '비밀번호 재설정 코드가 발송되었습니다.' : 'Reset code sent.'));
                    showModal('reset', 'email=' + encodeURIComponent(currentEmail));
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        }, 800);
    } catch (e) { showToast(e.message); }
};

window.showNotifications = async function () {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    try {
        const notifs = await api.getNotifications();
        let listHtml = notifs.length === 0 ? `<div style="text-align:center; padding:40px; color:var(--text-secondary);">${isKo ? '새로운 메시지가 없습니다.' : 'No notifications.'}</div>` : '';

        notifs.forEach(n => {
            listHtml += `<div class="card" style="margin-bottom:10px; padding:15px; position:relative; transition:all 0.2s; ${!n.is_read ? 'cursor:pointer; border-left:3px solid var(--accent-gold);' : 'opacity:0.7;'}" ${!n.is_read ? `onclick="readNotif('${n.id}')"` : ''}>
                <div style="font-weight:700; color:var(--accent-gold); margin-bottom:5px; display:flex; justify-content:space-between; align-items:center;">
                    <span>${n.title}</span>
                    ${!n.is_read ? `<span style="background:var(--accent-red); width:8px; height:8px; border-radius:50%; display:inline-block; box-shadow:0 0 5px rgba(239,68,68,0.5);"></span>` : ''}
                </div>
                <div style="font-size:0.85rem; line-height:1.4; white-space:pre-wrap;">${n.content}</div>
                <div style="font-size:0.65rem; color:var(--text-secondary); margin-top:10px;">
                    ${new Date(n.created_at).toLocaleString()}
                </div>
            </div>`;
        });

        m.innerHTML = `<div class="modal-backdrop">
            <div class="modal-content" style="max-width:500px; max-height:80vh; overflow-y:auto;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                    <h2 style="margin:0;">${isKo ? '알림 센터' : 'Notification Center'}</h2>
                    <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="showProfileModal()">${isKo ? '뒤로' : 'Back'}</button>
                </div>
                ${listHtml}
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
        await updateNotifBadge();
    } catch (e) { showToast(e.message); }
};

window.readNotif = async function (id) {
    try {
        await api.markNotificationRead(id);
        await showNotifications();
    } catch (e) { showToast(e.message); }
};

window.updateProfile = async function () {
    const name = document.getElementById('profile-name').value;
    const usdt = document.getElementById('profile-usdt').value;
    const thumb = document.getElementById('profile-thumbnail').value;
    const street = document.getElementById('profile-street')?.value || null;
    const street2 = document.getElementById('profile-street2')?.value || null;
    const city = document.getElementById('profile-city')?.value || null;
    const stateVal = document.getElementById('profile-state')?.value || null;
    const zip = document.getElementById('profile-zip')?.value || null;
    const country = document.getElementById('profile-country')?.value || null;
    const phone = document.getElementById('profile-phone')?.value || null;
    const usernameEl = document.getElementById('profile-username');
    const username = usernameEl ? usernameEl.value.trim() : null;

    // Client-side username validation
    if (usernameEl && username && username !== state.user.username) {
        if (!/^[a-zA-Z0-9_]+$/.test(username)) {
            showToast('Username must contain only letters, numbers, and underscores.', 'error');
            return;
        }
        if (username.length < 4) {
            showToast('Username must be 4 characters or longer.', 'error');
            return;
        }
    }

    // Client-side USDT wallet validation
    if (usdt && usdt.trim()) {
        const addr = usdt.trim();
        if (addr.length !== 34 || addr[0] !== 'T' || !/^[123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]+$/.test(addr)) {
            showToast('Invalid USDT TRC20 address. Must be 34 characters starting with T.', 'error');
            return;
        }
    }
    try {
        await apiCall('/api/auth/me', 'PATCH', {
            full_name: name,
            username: username,
            usdt_wallet_address: usdt,
            thumbnail_url: thumb,
            street: street,
            street2: street2,
            city: city,
            state: stateVal,
            zip_code: zip,
            country: country,
            phone: phone
        });
        await fetchCurrentUser();
        UI.requestUpdate();
        showToast('Profile updated');
    } catch (e) { showToast(e.message); }
};

window.uploadProfilePicture = async function (event) {
    const file = event.target.files[0];
    if (!file) return;
    const statusDiv = document.getElementById('profile-upload-status');
    const isKo = state.currentLang === 'ko';
    statusDiv.textContent = isKo ? '업로드 중...' : 'Uploading...';
    statusDiv.style.color = 'var(--accent-gold)';
    try {
        const token = localStorage.getItem('telox_token');
        const headers = {};
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch('/api/profile/upload-avatar', {
            method: 'POST',
            headers,
            body: formData
        });
        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `Upload failed: ${response.status}`);
        }
        const result = await response.json();
        const avatarUrl = result.thumbnail_url;
        document.getElementById('profile-thumbnail').value = avatarUrl;
        const previewImg = document.getElementById('profile-avatar-preview');
        const fallbackDiv = document.getElementById('profile-avatar-fallback');
        if (previewImg && fallbackDiv) {
            previewImg.src = avatarUrl;
            previewImg.style.display = 'block';
            fallbackDiv.style.display = 'none';
        }
        statusDiv.textContent = isKo ? '업로드 성공!' : 'Upload successful!';
        statusDiv.style.color = 'var(--accent-green)';
        showToast(isKo ? '프로필 사진이 업로드되었습니다.' : 'Profile photo uploaded.');
    } catch (e) {
        statusDiv.textContent = isKo ? '업로드 실패' : 'Upload failed';
        statusDiv.style.color = 'var(--accent-red)';
        showToast(e.message);
    }
};


window.updateLanguage = function (lang, currentModalType, modalParams) {
    state.currentLang = lang;
    localStorage.setItem('telox_lang', lang);
    if (typeof window.updateHeroText === 'function') window.updateHeroText();
    if (typeof window.updateNavText === 'function') window.updateNavText();
    if (state.user) {
        showProfileModal();
    } else if (currentModalType) {
        showModal(currentModalType, modalParams);
    }
    navigateTo(state.currentView);
};

window.sendAuthCode = async function () {
    const email = document.getElementById('auth-email').value;
    if (!email) return showToast('Please enter email first');
    try {
        await api.sendVerification(email, 'REGISTER');
        showToast('Verification code sent to your email');
    } catch (e) { showToast(e.message); }
};

window.logout = function () {
    showConfirmModal('Log Out', 'Are you sure?', async () => {
        try { await apiCall('/api/auth/logout', 'GET') } catch (e) { }
        state.token = null;
        state.user = null;
        localStorage.removeItem('telox_token');

        closeModal();
        state.lastRenderedView = null; // Force re-render
        navigateTo('dashboard');
        UI.requestUpdate();
        showToast('Logged out');
    });
};

window.showAddMemberModal = function (parentId, position, parentDisplay) {
    showModal('register', `upline_id=${parentId}&position=${position}&upline_display=${encodeURIComponent(parentDisplay)}`);
};

window.showInviteModal = function (parentId, position) {
    const m = document.getElementById('modal-container');
    const isKo = state.currentLang === 'ko';
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content"><h2>${isKo ? '회원 초대' : 'Invite Member'}</h2><p style="margin:10px 0; color:var(--text-secondary)">${isKo ? '이메일을 입력하여 초대 링크를 보내세요.' : 'Enter email to send an invitation link.'}</p><input type="email" id="invite-email" placeholder="Email" style="width:100%; padding:10px; margin-bottom:15px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;"><button class="btn-primary" style="width:100%" onclick="sendInvitation('${parentId || ''}', '${position || ''}')">${isKo ? '초대장 보내기' : 'Send Invitation'}</button><button class="modal-close" onclick="closeModal()">&times;</button></div></div>`;
    m.classList.remove('hidden');
};

window.sendInvitation = async function (pId, pos) {
    const email = document.getElementById('invite-email').value;
    if (!email) return showToast('Email required');
    try {
        await apiCall('/api/network/invite', 'POST', { email, parent_id: pId, position: pos });
        showToast('Invitation sent!');
        closeModal();
    } catch (e) { showToast(e.message); }
};

window.togglePasswordPeek = function (inputId, btnId) {
    var input = document.getElementById(inputId);
    var btn = document.getElementById(btnId);
    if (!input) return;
    var show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    if (btn) {
        btn.textContent = show ? '🙈' : '👁';
        btn.title = show ? 'Hide' : 'Show';
        btn.style.opacity = show ? '0.9' : '0.55';
    }
};

window.showModal = function (type, ps) {
    const m = document.getElementById('modal-container'),
        isL = type === 'login',
        isR = type === 'register',
        isF = type === 'forgot',
        isP = type === 'reset',
        isRec = type === 'recover',
        isRecConfirm = type === 'recover_confirm';
    const isAdminView = state.user && isAdmin(state.user);
    const isKo = state.currentLang === 'ko';
    const params = new URLSearchParams(ps || (isR ? window.location.search : ''));
    const sc = params.get('sponsor') || params.get('sponsor_code') || '';
    const up = params.get('upline_id');
    const pos = params.get('position');

    let title = t('loginTitle');
    if (isR) title = state.user ? t('addNewMember') : t('registerTitle');
    if (isF) title = t('forgotPassword');
    if (isP) title = t('passwordReset');
    if (isRec) title = isKo ? '임시 이메일 변경 / 본인 인증' : 'Change Temporary Email / Verify Identity';
    if (isRecConfirm) title = isKo ? '이메일 변경 인증' : 'Confirm Email Update';

    let formHtml = '';
    if (isL) {
        formHtml = `<form id="auth-form">
            <input type="text" id="auth-email" placeholder="${t('email')}" required>
            <div style="position:relative;">
                <input type="password" id="auth-password" placeholder="${t('password')}" required style="width:100%; padding-right:42px;">
                <button type="button" id="auth-password-peek" onclick="togglePasswordPeek('auth-password','auth-password-peek')" style="position:absolute; right:4px; top:50%; transform:translateY(-50%); background:transparent; border:none; cursor:pointer; font-size:1.05rem; padding:6px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button>
            </div>
            <div style="display:flex; justify-content:space-between; margin-top:-5px; margin-bottom:12px;">
                <a style="color:var(--accent-gold); cursor:pointer; font-size:0.8rem;" onclick="showModal('recover')">${isKo ? '임시 이메일 변경' : 'Change Temporary Email'}</a>
                <a style="color:var(--accent-gold); cursor:pointer; font-size:0.8rem;" onclick="showModal('forgot')">${t('forgotPasswordLink')}</a>
            </div>
            <button type="submit" class="btn-primary" style="width:100%;">${t('loginBtn')}</button>
        </form>`;
    } else if (isR) {
        const countryOptions = `
            <option value="+1" selected>🇺🇸 +1 (US/CA)</option>
            <option value="+82">🇰🇷 +82 (KR)</option>
            <option value="+81">🇯🇵 +81 (JP)</option>
            <option value="+86">🇨🇳 +86 (CN)</option>
            <option value="+63">🇵🇭 +63 (PH)</option>
            <option value="+84">🇻🇳 +84 (VN)</option>
            <option value="+60">🇲🇾 +60 (MY)</option>
            <option value="+62">🇮🇩 +62 (ID)</option>
            <option value="+65">🇸🇬 +65 (SG)</option>
            <option value="+66">🇹🇭 +66 (TH)</option>
            <option value="+91">🇮🇳 +91 (IN)</option>
            <option value="+44">🇬🇧 +44 (UK)</option>
            <option value="+61">🇦🇺 +61 (AU)</option>
            <option value="+52">🇲🇽 +52 (MX)</option>
            <option value="+55">🇧🇷 +55 (BR)</option>
            <option value="+34">🇪🇸 +34 (ES)</option>
            <option value="+49">🇩🇪 +49 (DE)</option>
            <option value="+33">🇫🇷 +33 (FR)</option>
            <option value="+64">🇳🇿 +64 (NZ)</option>
        `;

        const showVerification = !state.user;
        let verificationHtml = '';
        if (showVerification) {
            verificationHtml = `
            <div style="margin-bottom:15px; display:flex; gap:10px; align-items:flex-end;">
                <div style="flex:1;">
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('email') || 'Email'} *</label>
                    <input type="email" id="auth-email" placeholder="email@example.com" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
                <button type="button" class="btn-primary" style="padding:10px 15px; font-size:0.85rem; height:40px;" onclick="sendRegistrationCode()">${isKo ? '코드 전송' : 'Send Code'}</button>
            </div>
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('verificationCode') || 'Verification Code'} *</label>
                <input type="text" id="auth-verification-code" placeholder="Enter 6-digit code" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>`;
        } else {
            verificationHtml = `
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('email') || 'Email'} *</label>
                <input type="email" id="auth-email" placeholder="email@example.com" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>`;
        }

        const prefilledSponsor = sc || (state.user ? state.user.username : '');
        const prefilledUpline = params.get('upline_display') || up || '';
        const prefilledPos = pos || '';

        formHtml = `<form id="auth-form" style="text-align:left;">
            ${verificationHtml}
            
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '사용자명' : 'Username'} *</label>
                <input type="text" id="auth-username" placeholder="Username (letters, numbers, underscores)" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('fullName') || 'Full Name'} *</label>
                <input type="text" id="auth-name" placeholder="Full Name" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('password') || 'Password'} *</label>
                <div style="position:relative;">
                    <input type="password" id="auth-password" placeholder="Password" required style="width:100%; padding:10px; padding-right:42px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                    <button type="button" id="auth-password-peek" onclick="togglePasswordPeek('auth-password','auth-password-peek')" style="position:absolute; right:6px; top:50%; transform:translateY(-50%); background:transparent; border:none; cursor:pointer; font-size:1.05rem; padding:6px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button>
                </div>
            </div>

            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '추천인(스폰서) 사용자명' : 'Sponsor Username'} *</label>
                <input type="text" id="auth-sponsor-username" placeholder="Sponsor Username" required value="${prefilledSponsor}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>

            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '후원인(업라인) 사용자명' : 'Upline Username'} *</label>
                <input type="text" id="auth-upline-username" placeholder="Upline Username" required value="${prefilledUpline}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>

            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '위치 (좌/우)' : 'Position (Left/Right)'} *</label>
                <div style="display:flex; gap:20px; align-items:center; margin-top:5px;">
                    <label style="display:inline-flex; align-items:center; gap:6px; cursor:pointer;">
                        <input type="radio" name="auth-position" value="LEFT" required ${prefilledPos === 'LEFT' ? 'checked' : ''} style="cursor:pointer;">
                        <span>${isKo ? '좌측 (Left)' : 'Left'}</span>
                    </label>
                    <label style="display:inline-flex; align-items:center; gap:6px; cursor:pointer;">
                        <input type="radio" name="auth-position" value="RIGHT" required ${prefilledPos === 'RIGHT' ? 'checked' : ''} style="cursor:pointer;">
                        <span>${isKo ? '우측 (Right)' : 'Right'}</span>
                    </label>
                </div>
            </div>

            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin-bottom:15px;">
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('roleCenter') || 'Center'} *</label>
                    <select id="auth-center" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        <option value="" disabled selected>${isKo ? '로딩 중...' : 'Loading...'}</option>
                    </select>
                    <input type="text" id="auth-center-new" placeholder="${isKo ? '신규 센터명 입력 *' : 'Enter New Center *'}" style="display:none; margin-top:8px; width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
                <div>
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${t('roleBranch') || 'Branch'} *</label>
                    <select id="auth-branch" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        <option value="" disabled selected>${isKo ? '로딩 중...' : 'Loading...'}</option>
                    </select>
                    <input type="text" id="auth-branch-new" placeholder="${isKo ? '신규 지점명 입력 *' : 'Enter New Branch *'}" style="display:none; margin-top:8px; width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
            </div>

            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '전화번호' : 'Phone Number'}</label>
                <div style="display:flex; gap:8px;">
                    <select id="auth-phone-code" style="width:130px; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        ${countryOptions}
                    </select>
                    <input type="tel" id="auth-phone-number" placeholder="${isKo ? '전화번호 (선택)' : 'Phone (optional)'}" style="flex:1; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                </div>
            </div>

            <button type="submit" id="auth-register-btn" class="btn-primary" style="width:100%; padding:12px; border-radius:8px; font-size:1rem; margin-top:5px;">${t('registerBtn') || 'Sign Up'}</button>
        </form>`;
    } else if (isF) {
        formHtml = '<form id="forgot-form"><input type="email" id="forgot-email" placeholder="' + t('email') + '" required><button type="submit" class="btn-primary" style="width:100%;margin-top:10px">' + t('sendResetCode') + '</button></form>';
    } else if (isP) {
        const emailParam = params.get('email') || '';
        formHtml = '<form id="reset-form"><input type="email" id="reset-email" placeholder="' + t('email') + '" value="' + emailParam + '" required><input type="text" id="reset-code" placeholder="' + t('verificationCode') + '" required><div style="position:relative;"><input type="password" id="reset-password" placeholder="' + t('newPassword') + '" required style="width:100%; padding-right:42px;"><button type="button" id="reset-password-peek" onclick="togglePasswordPeek(\'reset-password\',\'reset-password-peek\')" style="position:absolute; right:4px; top:50%; transform:translateY(-50%); background:transparent; border:none; cursor:pointer; font-size:1.05rem; padding:6px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button></div><button type="submit" class="btn-primary" style="width:100%;margin-top:10px">' + t('resetPasswordBtn') + '</button></form>';
    } else if (isRec) {
        const oldEmailParam = params.get('old_email') || '';
        const teloxIdParam = params.get('telox_id') || '';
        formHtml = `<form id="recover-form">
            <p style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:15px; line-height:1.4;">
                ${isKo ? '본인 검증을 위해 기존 이메일, TeloX ID, 이름, 전화번호 중 <b>최소 2개 이상</b> 입력해 주세요.' : 'Please fill in <b>at least 2 matching fields</b> (Old Email, TeloX ID, Full Name, or Phone Number) to verify your identity.'}
            </p>
            <div style="font-size:0.75rem; color:var(--accent-red); margin-bottom:15px; line-height:1.4; padding:10px; border:1px solid rgba(239,68,68,0.2); border-radius:6px; background:rgba(239,68,68,0.05); font-weight:600;">
                ⚠️ ${isKo ? '주의: 새로운 이메일은 귀하의 로그인 ID로 영구 변경되며 시스템 내에서 고유해야 합니다.' : 'Notice: The new email will permanently replace your login ID and must be unique in our system.'}
            </div>
            
            <div style="margin-bottom:15px;">
                <input type="email" id="recover-old-email" placeholder="${isKo ? '기존 이메일 (선택)' : 'Old Email (Optional)'}" value="${oldEmailParam}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="margin-bottom:15px;">
                <input type="text" id="recover-telox-id" placeholder="${isKo ? 'TeloX ID (선택)' : 'TeloX ID (Optional)'}" value="${teloxIdParam}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="margin-bottom:15px;">
                <input type="text" id="recover-name" placeholder="${isKo ? '이름 (선택)' : 'Full Name (Optional)'}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="margin-bottom:15px;">
                <input type="text" id="recover-phone" placeholder="${isKo ? '전화번호 (선택)' : 'Phone Number (Optional)'}" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>

            <!-- Proposal banner -->
            <div style="margin-bottom:15px; padding:12px; border:1px dashed rgba(212,175,55,0.3); border-radius:8px; background:rgba(212,175,55,0.02); font-size:0.8rem; text-align:left;">
                <div style="font-weight:bold; color:var(--accent-gold); margin-bottom:4px;">
                    📧 ${isKo ? 'TeloXLife 공식 이메일(****@teloxlife.com)을 발급받으시겠습니까?' : 'would you like to have an email with us? ****@teloxlife.com ?'}
                </div>
                <div style="line-height:1.4; color:var(--text-secondary); margin-bottom:4px;">
                    ${isKo ? '예: ****@teloxlife.com 형태의 전용 이메일을 제공해 드립니다.' : 'e.g. username@teloxlife.com to use as your official email address.'}
                </div>
                <div style="color:var(--accent-gold); font-size:0.75rem; font-style:italic;">
                    ${isKo ? '💡 먼저 아래에 실제 개인 이메일을 입력하여 로그인을 복구하신 후, 로그인 후 프로필에서 바로 신청하실 수 있습니다.' : '💡 Please restore access with a personal email below first, then you can request it from your Profile after logging in.'}
                </div>
            </div>

            <div style="margin-bottom:15px;">
                <input type="email" id="recover-new-email" placeholder="${isKo ? '새로운 개인 이메일 입력 *' : 'Enter New Personal Email *'}" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <button type="submit" class="btn-primary" style="width:100%; margin-top:5px; padding:12px;">${isKo ? '인증 코드 전송' : 'Send Verification Code'}</button>
        </form>`;
    } else if (isRecConfirm) {
        const teloxIdParam = params.get('telox_id') || '';
        const oldEmailParam = params.get('old_email') || '';
        const newEmailParam = params.get('new_email') || '';
        formHtml = `<form id="recover-confirm-form">
            <p style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:15px; line-height:1.4;">
                ${isKo ? `변경할 이메일(<b>${newEmailParam}</b>)로 전송된 인증 코드를 
력해주세요.` : `Please enter the verification code sent to your new email (<b>${newEmailParam}</b>).`}
            </p>
            <input type="hidden" id="recover-confirm-telox-id" value="${teloxIdParam}">
            <input type="hidden" id="recover-confirm-old-email" value="${oldEmailParam}">
            <input type="hidden" id="recover-confirm-new-email" value="${newEmailParam}">
            <input type="text" id="recover-confirm-code" placeholder="${t('verificationCode')}" required style="width:100%; padding:10px; margin-bottom:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            <button type="submit" class="btn-primary" style="width:100%; margin-top:10px; padding:12px;">${isKo ? '이메일 변경 완료' : 'Confirm Email Update'}</button>
        </form>`;
    }

    const escapedPs = ps ? ps.replace(/'/g, "\\'") : '';
    const langSwitcher = `<div style="display:flex; justify-content:center; align-items:center; gap:10px; margin-bottom:20px; padding-bottom:15px; border-bottom:1px solid var(--border-light); width:100%;">
        <span style="font-size:0.82rem; color:var(--text-secondary);">${t('selectLang') || 'Language'}:</span>
        <select style="padding:8px 16px; border-radius:20px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); font-size:0.85rem; outline:none; cursor:pointer;" onchange="updateLanguage(this.value, '${type}', '${escapedPs}')">
            <option value="en" ${state.currentLang === 'en' ? 'selected' : ''}>🇺🇸 English</option>
            <option value="zh" ${state.currentLang === 'zh' ? 'selected' : ''}>🇨🇳 中文</option>
            <option value="es" ${state.currentLang === 'es' ? 'selected' : ''}>🇪🇸 Español</option>
            <option value="fr" ${state.currentLang === 'fr' ? 'selected' : ''}>🇫🇷 Français</option>
            <option value="ja" ${state.currentLang === 'ja' ? 'selected' : ''}>🇯🇵 日本語</option>
            <option value="ko" ${state.currentLang === 'ko' ? 'selected' : ''}>🇰🇷 한국어</option>
        </select>
    </div>`;

    m.innerHTML = `<div class="modal-backdrop">
        <div class="modal-content" style="max-height:85vh; overflow-y:auto;">
            <h2>${title}</h2>
            ${langSwitcher}
            ${formHtml}
            <p style="text-align:center;margin-top:16px;font-size:0.85rem;color:var(--text-secondary)" id="modal-footer">
                ${isL ? t('dontHaveAccount') + ' <a style="color:var(--accent-gold);cursor:pointer" id="switch-auth">' + t('registerBtn') + '</a>' : (isR && !state.user ? t('alreadyHaveAccount') + ' <a style="color:var(--accent-gold);cursor:pointer" id="switch-auth">' + t('loginBtn') + '</a>' : '')}
            </p>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;

    m.classList.remove('hidden');
    const sw = document.getElementById('switch-auth');
    if (sw) sw.onclick = () => showModal(isL ? 'register' : 'login');

    if (isR) {
        const centerSelect = document.getElementById('auth-center');
        const centerNewInput = document.getElementById('auth-center-new');
        if (centerSelect && centerNewInput) {
            centerSelect.onchange = () => {
                if (centerSelect.value === 'NEW') {
                    centerNewInput.style.display = 'block';
                    centerNewInput.required = true;
                    centerNewInput.focus();
                } else {
                    centerNewInput.style.display = 'none';
                    centerNewInput.required = false;
                }
            };
        }

        const branchSelect = document.getElementById('auth-branch');
        const branchNewInput = document.getElementById('auth-branch-new');
        if (branchSelect && branchNewInput) {
            branchSelect.onchange = () => {
                if (branchSelect.value === 'NEW') {
                    branchNewInput.style.display = 'block';
                    branchNewInput.required = true;
                    branchNewInput.focus();
                } else {
                    branchNewInput.style.display = 'none';
                    branchNewInput.required = false;
                }
            };
        }

        // Fetch and populate centers & branches from API
        (async () => {
            try {
                const data = await apiCall('/api/auth/centers-branches');
                if (centerSelect) {
                    centerSelect.innerHTML = `<option value="" disabled selected>${isKo ? '센터 선택' : 'Select Center'}</option>`;
                    (data.centers || []).forEach(c => {
                        centerSelect.innerHTML += `<option value="${c}">${c}</option>`;
                    });
                    centerSelect.innerHTML += `<option value="NEW">${isKo ? '+ 신규 센터 추가' : '+ Add New Center'}</option>`;
                }
                if (branchSelect) {
                    branchSelect.innerHTML = `<option value="" disabled selected>${isKo ? '지점 선택' : 'Select Branch'}</option>`;
                    (data.branches || []).forEach(b => {
                        branchSelect.innerHTML += `<option value="${b}">${b}</option>`;
                    });
                    branchSelect.innerHTML += `<option value="NEW">${isKo ? '+ 신규 지점 추가' : '+ Add New Branch'}</option>`;
                }
            } catch (e) {
                console.error('Failed to load centers/branches:', e);
                if (centerSelect) centerSelect.innerHTML = `<option value="" disabled selected>${isKo ? '로드 실패' : 'Load failed'}</option><option value="NEW">${isKo ? '+ 신규 센터 추가' : '+ Add New Center'}</option>`;
                if (branchSelect) branchSelect.innerHTML = `<option value="" disabled selected>${isKo ? '로드 실패' : 'Load failed'}</option><option value="NEW">${isKo ? '+ 신규 지점 추가' : '+ Add New Branch'}</option>`;
            }
        })();
    }

    if (isL || isR) {
        document.getElementById('auth-form').onsubmit = async e => {
            e.preventDefault();
            const em = document.getElementById('auth-email').value, pw = document.getElementById('auth-password').value;
            try {
                if (isL) { await window.loginUser(em, pw); }
                else {
                    const phoneCode = document.getElementById('auth-phone-code')?.value || '';
                    const phoneNum = document.getElementById('auth-phone-number')?.value || '';
                    const posRadio = document.querySelector('input[name="auth-position"]:checked');
                    const centerVal = document.getElementById('auth-center')?.value;
                    const branchVal = document.getElementById('auth-branch')?.value;

                    // Client-side validation for required fields
                    const username = document.getElementById('auth-username')?.value?.trim();
                    const sponsorUser = document.getElementById('auth-sponsor-username')?.value?.trim();
                    const uplineUser = document.getElementById('auth-upline-username')?.value?.trim();

                    if (!username) { showToast(isKo ? '사용자명을 입력해 주세요.' : 'Please enter a username.', 'error'); return; }
                    if (!sponsorUser) { showToast(isKo ? '스폰서 사용자명을 입력해 주세요.' : 'Please enter the sponsor username.', 'error'); return; }
                    if (!uplineUser) { showToast(isKo ? '업라인 사용자명을 입력해 주세요.' : 'Please enter the upline username.', 'error'); return; }
                    if (!posRadio) { showToast(isKo ? '좌측 또는 우측을 선택해 주세요.' : 'Please select Left or Right leg position.', 'error'); return; }
                    if (!centerVal || centerVal === '') { showToast(isKo ? '센터를 선택해 주세요.' : 'Please select a center.', 'error'); return; }
                    if (!branchVal || branchVal === '') { showToast(isKo ? '지점을 선택해 주세요.' : 'Please select a branch.', 'error'); return; }

                    await window.signUpUser({
                        email: em,
                        password: pw,
                        username: username,
                        full_name: document.getElementById('auth-name')?.value,
                        sponsor_username: sponsorUser,
                        upline_username: uplineUser,
                        position: posRadio.value,
                        center: (centerVal === 'NEW'
                            ? document.getElementById('auth-center-new')?.value
                            : centerVal) || null,
                        branch: (branchVal === 'NEW'
                            ? document.getElementById('auth-branch-new')?.value
                            : branchVal) || null,
                        phone_code: phoneCode || null,
                        phone_number: phoneNum || null,
                        phone: (phoneCode && phoneNum) ? (phoneCode + ' ' + phoneNum).trim() : null,
                        verification_code: document.getElementById('auth-verification-code')?.value || ''
                    });
                }
            } catch (err) { showToast(err.message); }
        }
    } else if (isF) {
        document.getElementById('forgot-form').onsubmit = async e => {
            e.preventDefault();
            const email = document.getElementById('forgot-email').value;
            try {
                await apiCall('/api/auth/request-password-reset', 'POST', { email: email, purpose: 'RESET' });
                showToast(t('resetCodeSent'));
                showModal('reset', 'email=' + encodeURIComponent(email));
            } catch (err) { showToast(err.message) }
        }
    } else if (isP) {
        document.getElementById('reset-form').onsubmit = async e => {
            e.preventDefault();
            try { await apiCall('/api/auth/reset-password', 'POST', { email: document.getElementById('reset-email').value, verification_code: document.getElementById('reset-code').value, password: document.getElementById('reset-password').value, purpose: 'RESET' }); showToast(t('passwordResetSuccess')); showModal('login'); } catch (err) { showToast(err.message) }
        }
    } else if (isRec) {
        document.getElementById('recover-form').onsubmit = async e => {
            e.preventDefault();
            const oldEmail = document.getElementById('recover-old-email').value.trim();
            const teloxId = document.getElementById('recover-telox-id').value.trim();
            const name = document.getElementById('recover-name').value.trim();
            const phone = document.getElementById('recover-phone').value.trim();
            const newEmail = document.getElementById('recover-new-email').value.trim();

            let filledCount = 0;
            if (oldEmail) filledCount++;
            if (teloxId) filledCount++;
            if (name) filledCount++;
            if (phone) filledCount++;

            if (filledCount < 2) {
                showToast(isKo ? '본인 검증을 위해 기존 이메일, TeloX ID, 이름, 전화번호 중 최소 2개 이상 입력해 주세요.' : 'Please fill in at least 2 matching fields (Old Email, TeloX ID, Full Name, or Phone Number) to verify your identity.', 'error');
                return;
            }

            try {
                await api.recoverPlaceholderEmail(oldEmail || null, teloxId || null, name || null, phone || null, newEmail);
                showToast(isKo ? '인증 코드가 새로운 이메일로 전송되었습니다.' : 'Verification code sent to your new email.', 'success');
                showModal('recover_confirm', `telox_id=${encodeURIComponent(teloxId)}&old_email=${encodeURIComponent(oldEmail)}&new_email=${encodeURIComponent(newEmail)}`);
            } catch (err) { showToast(err.message, 'error'); }
        };
    } else if (isRecConfirm) {
        document.getElementById('recover-confirm-form').onsubmit = async e => {
            e.preventDefault();
            const teloxId = document.getElementById('recover-confirm-telox-id').value.trim();
            const oldEmail = document.getElementById('recover-confirm-old-email').value.trim();
            const newEmail = document.getElementById('recover-confirm-new-email').value.trim();
            const code = document.getElementById('recover-confirm-code').value.trim();
            try {
                const res = await api.confirmPlaceholderRecovery(teloxId || null, oldEmail || null, newEmail, code);
                showToast(res.message || (isKo ? '이메일이 성공적으로 업데이트되었습니다. 이제 로그인할 수 있습니다.' : 'Email updated successfully! You can now log in.'), 'success');
                showModal('login');
            } catch (err) { showToast(err.message, 'error'); }
        };
    }
};

// PWA Install Logic
let deferredPrompt;

window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
});

window.addEventListener('appinstalled', () => {
    console.log('PWA was installed');
    const installBtn = document.getElementById('install-btn');
    if (installBtn) installBtn.style.display = 'none';
    showToast("App icon successfully created! Check your home screen or app drawer.", 8000);
});

const isIos = () => {
    const userAgent = window.navigator.userAgent.toLowerCase();
    return /iphone|ipad|ipod/.test(userAgent);
};
const isInStandaloneMode = () => ('standalone' in window.navigator) && (window.navigator.standalone);

window.showIosInstallModal = function () {
    const m = document.getElementById('modal-container');
    const isKo = state.currentLang === 'ko';
    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="text-align:center; max-width: 400px;">
            <h2 style="margin-bottom: 20px;">${isKo ? '앱 아이콘 만들기' : 'Create App Icon'}</h2>
            <p style="font-size: 1.1rem; margin-bottom: 20px; line-height: 1.5; color: var(--text-primary);">
                ${isKo ? '1. 브라우저의 <b style="color:var(--accent-gold);">점 3개(...) 메뉴</b>를 열고 <b style="color:var(--accent-gold);">공유</b> 버튼을 탭하세요.' : '1. Open the <b style="color:var(--accent-gold);">... menu</b> and tap the <b style="color:var(--accent-gold);">Share</b> button.'}
            </p>
            <div style="margin-bottom: 20px;">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="40" height="40" style="color:var(--accent-gold);">
                    <path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"></path>
                    <polyline points="16 6 12 2 8 6"></polyline>
                    <line x1="12" y1="2" x2="12" y2="15"></line>
                </svg>
            </div>
            <p style="font-size: 1.1rem; margin-bottom: 30px; line-height: 1.5; color: var(--text-primary);">
                ${isKo ? '2. <b style="color:var(--accent-gold);">홈 화면에 추가</b>를 선택하세요.' : '2. Select <b style="color:var(--accent-gold);">Add to Home Screen</b>.'}
            </p>
            <div style="margin-bottom: 30px;">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="40" height="40" style="color:var(--accent-gold);">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                    <line x1="12" y1="8" x2="12" y2="16"></line>
                    <line x1="8" y1="12" x2="16" y2="12"></line>
                </svg>
            </div>
            <button class="btn-primary" style="width:100%; padding:15px;" onclick="closeModal()">${isKo ? '확인' : 'Got it'}</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

const initInstallBtn = () => {
    const installBtn = document.getElementById('install-btn');
    if (installBtn) {
        if (isInStandaloneMode()) {
            installBtn.style.display = 'none';
            return;
        } else if (isIos()) {
            installBtn.innerHTML = '📱 direct ➔';
        }

        installBtn.addEventListener('click', () => {
            showConfirmModal('Create App Icon', 'Will you make an icon on your mobile device or computer going directly to this web app?', async () => {
                if (isIos() && !isInStandaloneMode()) {
                    showIosInstallModal();
                } else if (deferredPrompt) {
                    deferredPrompt.prompt();
                    const { outcome } = await deferredPrompt.userChoice;
                    console.log(`User response: ${outcome}`);
                    deferredPrompt = null;
                    installBtn.style.display = 'none';
                } else {
                    showIosInstallModal();
                }
            });
        });

        // Hide the button after 20 seconds with a premium smooth fade out to keep mobile display tidy
        setTimeout(() => {
            if (installBtn && installBtn.style.display !== 'none') {
                installBtn.style.transition = 'opacity 1.5s ease-out';
                installBtn.style.opacity = '0';
                setTimeout(() => {
                    installBtn.style.display = 'none';
                }, 1500);
            }
        }, 20000);
    }
};

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initInstallBtn);
} else {
    initInstallBtn();
}
