window.renderDashboard = async (c) => {
    if (!state.user) return;
    try {
        const u = await api.getWalletSummary();
        console.log('Wallet Summary API Response:', u);
        state.walletSummary = u; // Store for modal access
        const d = u.expected_distributions || { daily: 0, weekly: 0, monthly: 0 };
        const name = state.user.full_name || (state.user.email ? state.user.email.split('@')[0] : 'User');

        const isKo = state.currentLang === 'ko';
        const todayDate = new Date().toLocaleDateString(isKo ? 'ko-KR' : 'en-US', { month: 'short', day: 'numeric' });

        // Fetch pending airdrop events
        let pendingAirdrops = [];
        try {
            pendingAirdrops = await api.getPendingAirdropEvents();
// Start countdown timers for airdrop events
        if (pendingAirdrops && pendingAirdrops.length > 0) {
            startAirdropCountdowns(pendingAirdrops);
        }

    } catch (e) {
            console.warn('Pending airdrops not available:', e);
        }

        const sales = u.current_cycle_sales || 0;
        let mult = 0.64;
        if (sales >= 3000) {
            const r = (u.rank || 'GENERAL').toUpperCase();
            if (r.includes('STAR')) {
                mult = 2.0;
            } else if (r.includes('DIRECTOR') || r.includes('MASTER') || r.includes('GLOBALIST')) {
                mult = 3.0;
            } else {
                mult = 2.0;
            }
        }
        const cap = sales * mult;
        const received = u.current_cycle_income || 0;
        const pct = cap > 0 ? Math.min(100, (received / cap) * 100) : 0;
        const remaining = Math.max(0, cap - received);

        let qualificationProgressHtml = '';
        if (u.email !== 'usazeus1@gmail.com') {
            const pct_qual = Math.min(100, (sales / 3000) * 100);
            const needed = Math.max(0, 3000 - sales);
            qualificationProgressHtml = `
                <!-- Cap Qualification (64% vs 200%) Progress Bar -->
                <div style="margin-top:15px; padding:15px; background:rgba(255,255,255,0.02); border-radius:12px; border:1px solid rgba(255,255,255,0.04);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <div style="font-size:0.75rem; font-weight:600; color:var(--text-primary);">
                            ${isKo ? '본인 구매 한도 자격 ($3,000 기준)' : 'Self Purchase Cap Qualification (Target: $3,000)'}
                        </div>
                        <div style="font-size:0.75rem; color:${sales >= 3000 ? 'var(--accent-green)' : 'var(--accent-red)'}; font-weight:700;">
                            ${sales >= 3000 ? (isKo ? '200% 한도 자격 획득!' : '200% Limit Qualified!') : (isKo ? '64% 한도 제한 적용' : '64% Cap Applied')}
                        </div>
                    </div>
                    <div style="width:100%; height:8px; background:rgba(255,255,255,0.1); border-radius:4px; overflow:hidden; margin-bottom:8px;">
                        <div style="width:${pct_qual}%; height:100%; background:linear-gradient(90deg, ${sales >= 3000 ? '#10b981, #059669' : '#ef4444, #dc2626'}); border-radius:4px; transition: width 1s;"></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.68rem; color:var(--text-secondary);">
                        <span>${isKo ? '총 누적 본인 구매' : 'Accumulated'}: <b>$${fmt(sales)}</b></span>
                        ${needed > 0 ? `<span>${isKo ? '추가 구매 필요' : 'Needed for 200%'}: <b style="color:var(--accent-gold)">$${fmt(needed)}</b></span>` : `<span>${isKo ? '자격 완료' : 'Complete'} ✅</span>`}
                    </div>
                </div>

                <!-- Bonus Progress Bar -->
                <div style="margin-top:20px; padding:15px; background:rgba(255,255,255,0.03); border-radius:12px; border:1px solid rgba(255,255,255,0.05);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <div style="font-size:0.8rem; font-weight:600; color:var(--text-primary);">
                            ${state.currentLang === 'ko' ? '보상 수령 한도 (Bonus Cap)' : 'Bonus Earning Progress'}
                        </div>
                        <div style="font-size:0.75rem; color:var(--accent-gold); font-weight:700;">
                            ${(mult * 100)}% Limit
                        </div>
                    </div>
                    <div style="margin-bottom:10px; padding:8px 12px; background:rgba(255,215,0,0.06); border-radius:8px; border:1px solid rgba(255,215,0,0.15); display:flex; justify-content:space-between; align-items:center;">
                        <div style="font-size:0.7rem; color:var(--text-secondary);">
                            ${isKo ? '현재 직급' : 'Current Rank'}:
                            <span style="color:var(--accent-gold); font-weight:700; margin-left:4px;">
                                ${(() => {
                                    const r = (u.rank || '').toUpperCase();
                                    let stars = '';
                                    if (r.includes('1 STAR') || r.includes('1스타')) stars = ' ⭐';
                                    else if (r.includes('2 STAR') || r.includes('2스타')) stars = ' ⭐⭐';
                                    else if (r.includes('3 STAR') || r.includes('3스타')) stars = ' ⭐⭐⭐';
                                    else if (r.includes('DIRECTOR') || r.includes('MASTER') || r.includes('GLOBALIST')) stars = ' 👑';
                                    return (u.rank || (isKo ? '일반' : 'General')) + stars;
                                })()}
                            </span>
                        </div>
                        <div style="font-size:0.65rem; color:var(--text-secondary);">
                            ${isKo ? '구매 기준' : 'Cycle Purchase'}: <b style="color:white;">$${fmt(sales)}</b> / <b>$${fmt(cap)}</b> ${isKo ? '한도' : 'Cap'}
                        </div>
                    </div>
                    <div style="width:100%; height:12px; background:rgba(255,255,255,0.1); border-radius:6px; overflow:hidden; position:relative; margin-bottom:8px;">
                        <div style="width:${pct}%; height:100%; background:linear-gradient(90deg, var(--accent-gold), #f59e0b); border-radius:6px; transition: width 1s ease-out;"></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.7rem; color:var(--text-secondary);">
                        <span>${state.currentLang === 'ko' ? '수령액' : 'Received'}: <b>$${fmt(received)}</b></span>
                        <span>${state.currentLang === 'ko' ? '남은 한도' : 'Remaining'}: <b>$${fmt(remaining)}</b></span>
                    </div>
                    ${pct >= 90 ? `<div style="margin-top:8px; font-size:0.65rem; color:var(--accent-red); font-weight:600; text-align:center;">
                        ${state.currentLang === 'ko' ? '⚠️ 한도 도달 임박! 추가 구매로 한도를 갱신하세요.' : '⚠️ Cap nearly reached! Purchase more to renew your limit.'}
                    </div>` : ''}
                </div>
            `;
        }

        c.innerHTML = `<div class="view-title"> ${t('welcomeBack')} ${name}!</div>
            ${(pendingAirdrops && pendingAirdrops.length > 0) ? `
            <div class="card" style="margin-bottom:16px; border:2px solid rgba(255,165,0,0.4); background:linear-gradient(135deg,rgba(255,165,0,0.1),rgba(255,165,0,0.02)); box-shadow:0 0 20px rgba(255,165,0,0.1);">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px; padding:0 4px;">
                    <span style="font-size:1.3rem; animation:pulse 1.5s infinite;">🪙</span>
                    <div style="font-size:0.95rem; font-weight:800; color:var(--accent-gold);">${isKo ? 'Telox 코인 에어드랍 이벤트 진행 중!' : 'TeloX Coin Airdrop Event Active!'}</div>
                </div>
                ${pendingAirdrops.map(e => `
                <div style="background:rgba(0,0,0,0.2); border-radius:10px; padding:14px; margin-bottom:8px; border:1px solid rgba(255,165,0,0.3);">
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:6px;">${e.description || (isKo ? 'Telox 코인 에어드랍 이벤트' : 'TeloX Coin Airdrop Event')}</div>
                    <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:10px;">
                        <div style="font-size:0.7rem; color:var(--accent-gold); font-weight:700;">💎 ${e.amount_per_member} ${isKo ? '코인' : 'Coins'}</div>
                        <div style="font-size:0.65rem; color:var(--text-secondary);">⏱️ <span id="airdrop-countdown-dash-${e.event_id}" style="font-weight:700; color:var(--accent-red);">${e.seconds_remaining}s</span> ${isKo ? '남음' : 'left'}</div>
                    </div>
                    <button onclick="claimAirdropEventDash('${e.event_id}', ${e.requires_code ? 'true' : 'false'})" style="width:100%; padding:12px; background:linear-gradient(90deg,var(--accent-gold),#ffaa00); color:#000; border:none; border-radius:8px; font-weight:800; font-size:0.85rem; cursor:pointer; box-shadow:0 4px 15px rgba(255,165,0,0.3);">
                        ${isKo ? '🪙 Telox 코인 받기' : '🪙 Get TeloX Coins'}
                    </button>
                </div>
                `).join('')}
            </div>
            <style>
                @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
            </style>` : ''}
            <div class="balance-grid">
                <div class="balance-card card-glow" onclick="navigateTo('wallet')" style="cursor:pointer">
                    <div class="balance-label">💵 ${t('cashWallet')}</div>
                    <div class="balance-value" style="color:var(--accent-gold)">$${fmt(u.cash_wallet)}</div>
                    <div style="font-size:0.65rem; color:var(--text-secondary); margin-top:4px;">${isKo ? '지갑으로 이동' : 'Click to view'}</div>
                </div>
                <div class="balance-card" onclick="navigateTo('wallet')" style="cursor:pointer">
                    <div class="balance-label">🗓️ ${isKo ? '오늘의 총 수익' : "Today's Total Income"}</div>
                    <div class="balance-value" style="color:var(--accent-green)">$${fmt(u.today_acquisition || 0)}</div>
                    <div style="font-size:0.65rem; color:var(--text-secondary); margin-top:4px;">${todayDate} (PST)</div>
                </div>
                <div class="balance-card" onclick="navigateTo('wallet')" style="cursor:pointer; border:1px solid rgba(255,215,0,0.2);">
                    <div class="balance-label">💎 ${isKo ? '오늘의 데일리 수당' : "Today's Daily Bonus"}</div>
                    <div class="balance-value" style="color:var(--accent-gold); font-size:1.1rem;">$${fmt(u.today_daily_dividend || 0)}</div>
                </div>
                <div class="balance-card" onclick="navigateTo('wallet')" style="cursor:pointer; border:1px solid rgba(59,130,246,0.2);">
                    <div class="balance-label">🤝 ${isKo ? '오늘의 추천 수당' : "Today's Sponsor Comm."}</div>
                    <div class="balance-value" style="color:#3b82f6; font-size:1.1rem;">$${fmt(u.today_commission || 0)}</div>
                </div>
                ${(u.today_rank_bonus || 0) > 0 ? `
                <div class="balance-card" onclick="navigateTo('wallet')" style="cursor:pointer; border:1px solid rgba(168,85,247,0.2);">
                    <div class="balance-label">🎖️ ${isKo ? '오늘의 직급 배당' : "Today's Ranker's Bonus"}</div>
                    <div class="balance-value" style="color:#a855f7; font-size:1.1rem;">$${fmt(u.today_rank_bonus)}</div>
                </div>` : ''}
            </div>

            <div class="card">
                <div class="section-title" style="display:flex; align-items:center;">
                    ${t('qualification')} 
                </div>
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap:10px; margin-top:10px;">
                    <div style="background:var(--bg-tertiary); padding:12px; border-radius:10px; text-align:center;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${t('rank')}</div>
                        <div class="rank-badge" style="display:inline-flex; align-items:center; justify-content:center; gap:4px;">
                            <span>${u.rank || t('general')}</span>
                            ${(() => {
                                const r = (u.rank || '').toUpperCase();
                                let stars = '';
                                if (r.includes('1 STAR') || r.includes('1스타')) stars = '⭐';
                                else if (r.includes('2 STAR') || r.includes('2스타')) stars = '⭐⭐';
                                else if (r.includes('3 STAR') || r.includes('3스타')) stars = '⭐⭐⭐';
                                else if (r.includes('DIRECTOR') || r.includes('MASTER') || r.includes('GLOBALIST')) stars = '👑';
                                else if (r.includes('GENERAL') || r.includes('일반')) stars = '';
                                else if (u.rank) stars = '⭐';
                                return stars ? `<span style="color:var(--accent-gold); font-size:0.95rem; margin-left:4px;">${stars}</span>` : '';
                            })()}
                        </div>
                    </div>
                    <div style="background:var(--bg-tertiary); padding:12px; border-radius:10px; text-align:center;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '평가 누적 본인 구매' : 'Qualifying Purchases (Total)'}</div>
                        <div style="font-weight:700; color:var(--accent-green); font-size:0.95rem;">$${fmt(sales)}</div>
                    </div>
                    <div style="background:var(--bg-tertiary); padding:12px; border-radius:10px; text-align:center;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '총 보상 수령 한도' : 'Total Bonus Cap'}</div>
                        <div style="font-weight:700; color:white; font-size:0.95rem;">$${fmt(cap)}</div>
                    </div>
                    ${u.is_center_role ? `
                    <div style="background:rgba(255,215,0,0.08); padding:12px; border-radius:10px; text-align:center; border:1px solid rgba(255,215,0,0.3); box-shadow: 0 4px 15px rgba(255,215,0,0.05);">
                        <div style="font-size:0.7rem; color:var(--accent-gold); margin-bottom:4px; font-weight:700; letter-spacing:0.5px; text-transform:uppercase;">🏢 ${t('roleCenter')}</div>
                        <div style="font-weight:800; font-size:0.95rem; color:white; margin-bottom:6px;">
                            ${(() => {
                                const cName = (u.center || state.user.center || '').trim();
                                if (cName === 'B.E' || cName === 'B.E.' || cName === 'BaldEagle') {
                                    return 'BaldEagle';
                                }
                                return cName.toLowerCase() === 'usa' ? 'USA' : cName;
                            })()}
                        </div>
                        <div style="font-size:0.65rem; color:var(--text-secondary); border-top:1px solid rgba(255,255,255,0.06); padding-top:6px; margin-top:4px;">
                            ${isKo ? '누적 수당' : 'Accumulated'}: <span style="color:var(--accent-gold); font-weight:700;">$${fmt(u.total_center_bonus || 0)}</span>
                        </div>
                    </div>` : ''}
                    ${u.is_branch_role ? `
                    <div style="background:rgba(59,130,246,0.08); padding:12px; border-radius:10px; text-align:center; border:1px solid rgba(59,130,246,0.3); box-shadow: 0 4px 15px rgba(59,130,246,0.05);">
                        <div style="font-size:0.7rem; color:#00A3FF; margin-bottom:4px; font-weight:700; letter-spacing:0.5px; text-transform:uppercase;">🏛️ ${t('roleBranch')}</div>
                        <div style="font-weight:800; font-size:0.95rem; color:white; margin-bottom:6px;">
                            ${(() => {
                                const bName = (u.branch || state.user.branch || '').trim();
                                return bName ? (bName.charAt(0).toUpperCase() + bName.slice(1)) : '';
                            })()}
                        </div>
                        <div style="font-size:0.65rem; color:var(--text-secondary); border-top:1px solid rgba(255,255,255,0.06); padding-top:6px; margin-top:4px;">
                            ${isKo ? '누적 수당' : 'Accumulated'}: <span style="color:#00A3FF; font-weight:700;">$${fmt(u.total_branch_bonus || 0)}</span>
                        </div>
                    </div>` : ''}
                </div>

                ${qualificationProgressHtml}
            </div>

            <div class="card">
                <div class="section-title">📈 ${state.currentLang === 'ko' ? '수당 획득 현황 (Achievements)' : 'Achievements'}</div>
                <div class="balance-grid" style="margin-top:10px;">
                    <div class="balance-card" style="background:var(--bg-tertiary);">
                        <div class="balance-label" style="font-size:0.7rem;">${state.currentLang === 'ko' ? '데일리 수당 (Daily Bonus)' : 'Daily Bonus'}</div>
                        <div class="balance-value" style="font-size:1.1rem; ${(u.today_acquisition || 0) > 0 ? 'color:var(--accent-green);' : ''}">$${fmt(u.today_acquisition || 0)}</div>
                    </div>
                    <div class="balance-card" style="background:var(--bg-tertiary);">
                        <div class="balance-label" style="font-size:0.7rem;">${state.currentLang === 'ko' ? '스타 직급 주간 수당' : 'Weekly for Star Ranker'}</div>
                        <div class="balance-value" style="font-size:1.1rem; ${Math.max(0, u.weekly_acquisition || 0) > 0 ? 'color:#a855f7;' : ''}">$${fmt(Math.max(0, u.weekly_acquisition || 0))}</div>
                        <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:5px; font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                            ${(() => {
                                const r = (u.rank || '').toUpperCase();
                                const isStar = r.includes('STAR') || r.includes('스타');
                                return isStar ? `🎖️ ${u.rank}` : `🎖️ —`;
                            })()}
                        </div>
                    </div>
                    <div class="balance-card" style="background:var(--bg-tertiary);">
                        <div class="balance-label" style="font-size:0.7rem;">${state.currentLang === 'ko' ? '이사 직급 월간 수당' : 'Monthly for Director+'}</div>
                        <div class="balance-value" style="font-size:1.1rem; ${(u.monthly_acquisition || 0) > 0 ? 'color:#a855f7;' : ''}">$${fmt(u.monthly_acquisition || 0)}</div>
                        <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:5px; font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                            ${(() => {
                                const r = (u.rank || '').toUpperCase();
                                const isDir = r.includes('DIRECTOR') || r.includes('MASTER') || r.includes('GLOBALIST') || r.includes('이사') || r.includes('글로벌리스트') || r.includes('글로벌이사');
                                return isDir ? `👔 ${u.rank}` : `👔 —`;
                            })()}
                        </div>
                    </div>
                    ${(isAdmin(state.user) || u.is_center_role || u.is_branch_role) ? `
                    <div class="balance-card" style="background:var(--bg-tertiary);">
                        <div class="balance-label" style="font-size:0.7rem;">${state.currentLang === 'ko' ? '관리자 월간 수당' : 'Monthly for Management'}</div>
                        <div class="balance-value" style="font-size:1.1rem; ${(u.monthly_management || 0) > 0 ? 'color:#3b82f6;' : ''}">$${fmt(u.monthly_management || 0)}</div>
                        <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:5px; font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                            ${state.currentLang === 'ko' ? '🏢 센터 / 지사' : '🏢 Center / Branch'}
                        </div>
                    </div>` : ''}
                </div>
            </div>

    `;
    } catch (e) {
        console.error('Dashboard error:', e);
        renderDashboardFallback(c);
    }
};


window.renderDashboardFallback = (c) => {
    c.innerHTML = `<div class="card" style="text-align:center; padding:40px;">
        <h2>${t('welcomeBack')}</h2>
        <p style="margin:20px 0; color:var(--text-secondary)">Unable to load dashboard data. Please try again.</p>
        <button class="btn-primary" onclick="navigateTo('dashboard')">Retry</button>
    </div>`;
};

window.getRankProgress = (u) => {
    const s = u.accumulated_sales || 0;
    let next = '1 Star', thr = 1000;
    if (s >= 300000) return '<div style="margin-top:12px;font-size:0.75rem;color:var(--accent-gold)">★ Maximum Rank Achieved</div>';
    if (s >= 100000) { next = 'Globalist'; thr = 300000 }
    else if (s >= 30000) { next = 'Master'; thr = 100000 }
    else if (s >= 10000) { next = 'Director'; thr = 30000 }
    else if (s >= 5000) { next = '3 Star'; thr = 10000 }
    else if (s >= 1000) { next = '2 Star'; thr = 5000 }
    const pct = Math.min((s / thr) * 100, 100);
    return `<div style="margin-top:12px">
        <div style="display:flex;justify-content:space-between;font-size:0.7rem;color:var(--text-secondary)">
            <span>${t('progressTo')} ${next}</span>
            <span>$${fmt(s, 0)} / $${fmt(thr, 0)}</span>
        </div>
        <div class="progress-bar"><div class="progress-fill" style="width: ${pct}%"></div></div>
    </div>`;
};

// Airdrop countdown timer
window.startAirdropCountdowns = function(airdrops) {
    if (!airdrops || airdrops.length === 0) return;
    const update = () => {
        airdrops.forEach(e => {
            const rem = Math.max(0, e.seconds_remaining);
            const el = document.getElementById(`airdrop-countdown-dash-${e.event_id}`);
            if (el) {
                const m = Math.floor(rem / 60);
                const s = rem % 60;
                el.textContent = `${m}:${s.toString().padStart(2, '0')}`;
            }
        });
    };
    update();
    if (!window._airdropCountdownInterval) {
        window._airdropCountdownInterval = setInterval(update, 1000);
    }
};

// Claim airdrop from dashboard
window.claimAirdropEventDash = async function(eventId, requiresCode) {
    if (requiresCode) {
        await promptAirdropCode(eventId);
        return;
    }
    try {
        const res = await api.claimAirdropEvent(eventId);
        if (res && res.message) {
            alert((state.currentLang === 'ko' ? '수령 완료! +' : 'Claimed! +') + (res.amount || 0) + ' Coins');
            const dashEl = document.getElementById('view-dashboard') || document.querySelector('.view-content');
            if (dashEl) renderDashboard(dashEl);
        }
    } catch (e) {
        alert('Error: ' + e.message);
    }
};

window.promptAirdropCode = function(eventId) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.classList.remove('hidden');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width:400px; padding:20px; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px;">
        <h2 style="font-size:1.1rem; font-weight:800; margin-bottom:10px; color:var(--accent-gold); display:flex; align-items:center; gap:8px;">
            🪙 ${isKo ? '에어드랍 인증 코드 입력' : 'Enter Airdrop Auth Code'}
        </h2>
        <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:15px; line-height:1.5;">
            ${isKo ? '진행자(컨덕터)로부터 받은 인증 코드를 입력하세요.' : 'Enter the auth code you received from the conductor.'}
        </div>
        <input type="text" id="airdrop-code-input" maxlength="10" placeholder="••••••" style="width:100%; padding:12px; background:var(--bg-tertiary); border:1px solid rgba(255,255,255,0.1); border-radius:8px; color:white; font-size:1.1rem; text-align:center; letter-spacing:4px; text-transform:uppercase; box-sizing:border-box; margin-bottom:15px;">
        <button id="airdrop-code-submit" class="btn-primary" onclick="submitAirdropCode('${eventId}')" style="width:100%; padding:12px; background:var(--accent-gold); color:black; border:none; border-radius:8px; font-weight:800; cursor:pointer;">
            ${isKo ? '코인 수령하기' : 'Claim Coins'}
        </button>
        <button class="btn-outline" onclick="closeModal()" style="width:100%; margin-top:8px; padding:10px; border:none; color:var(--text-secondary); background:none; cursor:pointer;">${isKo ? '취소' : 'Cancel'}</button>
    </div></div>`;
    const inp = document.getElementById('airdrop-code-input');
    if (inp) { inp.focus(); inp.addEventListener('keydown', ev => { if (ev.key === 'Enter') submitAirdropCode('${eventId}'); }); }
};

window.submitAirdropCode = async function(eventId) {
    const code = document.getElementById('airdrop-code-input').value.trim();
    if (!code) { alert(state.currentLang === 'ko' ? '인증 코드를 입력해 주세요.' : 'Please enter the auth code.'); return; }
    const btn = document.getElementById('airdrop-code-submit');
    if (btn) btn.disabled = true;
    try {
        const res = await api.claimAirdropEvent(eventId, code);
        closeModal();
        if (res && res.message) {
            alert((state.currentLang === 'ko' ? '수령 완료! +' : 'Claimed! +') + (res.amount || 0) + ' Coins');
            const dashEl = document.getElementById('view-dashboard') || document.querySelector('.view-content');
            if (dashEl) renderDashboard(dashEl);
        }
    } catch (e) {
        alert('Error: ' + e.message);
        const btn2 = document.getElementById('airdrop-code-submit');
        if (btn2) btn2.disabled = false;
    }
};

// Export for admin.js
window.claimAirdropEvent = window.claimAirdropEventDash;
