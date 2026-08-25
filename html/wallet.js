window.renderWallet = async (c) => {
    const isKo = state.currentLang === 'ko';

    if (!state.user) {
        c.innerHTML = `
            <div class="view-title">${t('navWallet')}</div>
            <div class="card" style="text-align:center; padding: 40px 20px;">
                <div style="font-size: 3rem; margin-bottom: 20px;">🔒</div>
                <h3 style="margin-bottom: 10px;">${isKo ? '지갑은 비공개입니다' : 'Wallet is Private'}</h3>
                <p style="color: var(--text-secondary); margin-bottom: 20px;">
                    ${isKo ? '지갑 내용을 확인하시려면 먼저 로그인을 해주세요.' : 'Wallet is totally private. Please log in for you to look into your wallet.'}
                </p>
                <button class="btn-primary" onclick="showModal('login')">${t('loginBtn')}</button>
            </div>
        `;
        return;
    }

    try {
        const u = await api.getWalletSummary();
        state.walletSummary = u;
        const txns = await api.getWalletTransactions();
        const todayTxns = await api.getTodayTransactions();
        const isKo = state.currentLang === 'ko';
        
        const cashWallet = u.cash_wallet;
        const pending = u.pending_payout_total || 0;
        const available = Math.max(0, u.paying_out_available || 0);

        // Today's date formatted
        const todayDate = new Date().toLocaleDateString(isKo ? 'ko-KR' : 'en-US', { month: 'short', day: 'numeric' });
        const todayDividend = u.today_acquisition || 0;
        const todayDailyBonus = u.today_daily_dividend || 0;
        const todayRankBonus = u.today_rank_bonus || 0;
        const todayCommission = u.today_commission || 0;

        // Store accumulated totals globally for detail panels
        window._totalCommission = u.total_commission || 0;
        window._totalRankBonus = u.total_rank_bonus || 0;
        window._totalDailyDividend = u.total_daily_dividend || 0;
        window._totalIncome = u.cash_accumulated || 0;
        // Store today values for detail panel sub-banners
        window._todayCommission = todayCommission;
        window._todayRankBonus = todayRankBonus;
        window._todayDailyBonus = todayDailyBonus;
        window._todayDividend = todayDividend;

        // Build wallet summary cards (TOTAL ACCUMULATED values)
        let dividendCardsHtml = '<div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap:12px; margin-bottom:20px;">';

        // Total Purchases Card
        dividendCardsHtml += `<div class="balance-card" onclick="showPurchaseHistory(false)" style="cursor:pointer; border:1px solid rgba(239,68,68,0.3); background:linear-gradient(135deg, rgba(239,68,68,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(239,68,68,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">🛒 ${isKo ? '총 본인 구매' : 'Total Purchases'}</div>
            <div class="balance-value" style="color:var(--accent-red); font-size:1.3rem; font-weight:800;">$${fmt(u.accumulated_sales || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
        </div>`;

        // Purchase since (re)new Card
        dividendCardsHtml += `<div class="balance-card" onclick="showPurchaseHistory(true)" style="cursor:pointer; border:1px solid rgba(239,68,68,0.3); background:linear-gradient(135deg, rgba(239,68,68,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(239,68,68,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">🔄 ${isKo ? '갱신 이후 본인 구매' : 'Purchase since (re)new'}</div>
            <div class="balance-value" style="color:var(--accent-red); font-size:1.3rem; font-weight:800;">$${fmt(u.current_cycle_sales || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
        </div>`;

        // Card 1: Total Income (accumulated)
        dividendCardsHtml += `<div class="balance-card" id="today-dividend-card" onclick="toggleTodayDetail('all')" style="cursor:pointer; border:1px solid rgba(76,175,80,0.3); background:linear-gradient(135deg, rgba(76,175,80,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(76,175,80,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">💰 ${isKo ? '총 수익' : 'Total Income'}</div>
            <div class="balance-value" style="color:var(--accent-green); font-size:1.3rem; font-weight:800;">$${fmt(u.cash_accumulated || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
        </div>`;

        // Card 2: Total Daily Bonus (accumulated)
        dividendCardsHtml += `<div class="balance-card" id="today-bonus-card" onclick="toggleTodayDetail('daily')" style="cursor:pointer; border:1px solid rgba(255,215,0,0.3); background:linear-gradient(135deg, rgba(255,215,0,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(255,215,0,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">💎 ${isKo ? '총 데일리 수당' : 'Total Daily Bonus'}</div>
            <div class="balance-value" style="color:var(--accent-gold); font-size:1.3rem; font-weight:800;">$${fmt(u.total_daily_dividend || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
        </div>`;

        // Card 3: Total Sponsor Commission (accumulated)
        dividendCardsHtml += `<div class="balance-card" id="today-comm-card" onclick="toggleTodayDetail('comm')" style="cursor:pointer; border:1px solid rgba(59,130,246,0.3); background:linear-gradient(135deg, rgba(59,130,246,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(59,130,246,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">🤝 ${isKo ? '총 추천 수당' : 'Total Sponsor Comm.'}</div>
            <div class="balance-value" style="color:#3b82f6; font-size:1.3rem; font-weight:800;">$${fmt(u.total_commission || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
        </div>`;

        // Card 4: Total Rank Bonus (accumulated, show always now since it's lifetime)
        if ((u.total_rank_bonus || 0) > 0) {
            dividendCardsHtml += `<div class="balance-card" id="today-rank-card" onclick="toggleTodayDetail('rank')" style="cursor:pointer; border:1px solid rgba(168,85,247,0.3); background:linear-gradient(135deg, rgba(168,85,247,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(168,85,247,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
                <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">🎖️ ${isKo ? '총 직급 배당' : "Total Ranker's Bonus"}</div>
                <div class="balance-value" style="color:#a855f7; font-size:1.3rem; font-weight:800;">$${fmt(u.total_rank_bonus || 0)}</div>
                <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '상세보기' : 'Tap to view'}</div>
            </div>`;
        }

        // Card 5: Total Paid Out (finalized payouts)
        dividendCardsHtml += `<div class="balance-card" id="paidout-card" onclick="togglePayoutRequests()" style="cursor:pointer; border:1px solid rgba(255,152,0,0.3); background:linear-gradient(135deg, rgba(255,152,0,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(255,152,0,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">💸 ${isKo ? '총 출금 완료액' : 'Total Paid Out'}</div>
            <div class="balance-value" style="color:#ff9800; font-size:1.3rem; font-weight:800;">$${fmt(u.total_paid_out || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px; display:flex; align-items:center; justify-content:center; gap:4px;"><span id="payout-toggle-arrow">▼</span> ${isKo ? '출금 신청 내역 보기' : 'Tap to view details'}</div>
        </div>`;

        dividendCardsHtml += '</div>';
        dividendCardsHtml += '<div id="today-detail-panel" style="display:none; margin-bottom:20px;"></div>';


        // Rank display with icons/colors matching admin panel
        const rankInfo = (() => {
            const r = state.user.rank || 'General';
            const isKo = state.currentLang === 'ko';
            const labels = {
                'General': {icon: '', label: isKo ? '일반' : 'General', color: 'var(--text-secondary)', bg: 'rgba(255,255,255,0.1)', icon: ''},
                '1 Star': {icon: '⭐', label: '1 Star', color: '#ffd700', bg: 'rgba(255,215,0,0.1)', icon: '⭐'},
                '2 Star': {icon: '⭐⭐', label: '2 Star', color: '#ffa500', bg: 'rgba(255,165,0,0.1)', icon: '⭐⭐'},
                '3 Star': {icon: '⭐⭐⭐', label: '3 Star', color: '#ff4500', bg: 'rgba(255,69,0,0.1)', icon: '⭐⭐⭐'},
                'Director': {icon: '👑', label: isKo ? '디렉터' : 'Director', color: '#00bfff', bg: 'rgba(0,191,255,0.1)', icon: '👑'},
                'Master': {icon: '👑', label: 'Master', color: '#a78bfa', bg: 'rgba(167,139,250,0.1)', icon: '👑'},
                'Globalist': {icon: '👑', label: 'Globalist', color: '#ec4899', bg: 'rgba(236,72,153,0.1)', icon: '👑'},
                'General': {icon: '', label: isKo ? '일반' : 'General', color: 'var(--text-secondary)', bg: 'rgba(255,255,255,0.1)', icon: ''}
            };
            return labels[state.user.rank] || labels['General'];
        })();
        const rankHtml = '<div style="display:flex; align-items:center; gap:8px; margin:16px 0 16px 0; padding:10px 12px; background:' + rankInfo.bg + '; border-radius:8px; border:1px solid ' + rankInfo.color + '33;">' +
            '<span style="font-size:1.2rem;">' + rankInfo.icon + '</span>' +
            '<span style="font-weight:700; font-size:1rem; color:' + rankInfo.color + ';">' + rankInfo.label + '</span>' +
            '<span style="font-size:0.7rem; color:var(--text-secondary); margin-left:auto;">' + (state.currentLang === 'ko' ? '직급' : 'Rank') + '</span>' +
        '</div>';

let walletHtml = '<div class="view-title">' + t('navWallet') + '</div>' +
            rankHtml +
            dividendCardsHtml +
            '<div class="balance-grid">' +
                '<div class="balance-card card-glow">' +
                    '<div class="balance-label">' + t('cashWallet') + '</div>' +
                    '<div class="wallet-balance">$' + fmt(u.cash_wallet) + '</div>' +
                '</div>' +
                '<div class="balance-card">' +
                    '<div class="balance-label">' + t('teloxCoins') + '</div>' +
                    '<div class="balance-value" style="color:var(--accent-gold)">' + fmt(u.telox_coins, 2) + '</div>' +
                '</div>' +
            '</div>' +

            '<div class="card" style="margin-top:16px; border:1px solid rgba(212,175,55,0.35); background:linear-gradient(135deg, rgba(212,175,55,0.07), rgba(0,0,0,0));">' +
                '<div style="display:flex; gap:10px; flex-wrap:wrap;">' +
                    '<button class="btn-primary" style="flex:1; min-width:190px; padding:14px; font-weight:800;" onclick="openUnifiedWithdraw()">🚀 ' + (isKo ? '출금 하기' : 'Withdraw') + '</button>' +
                '</div>' +
                '<div style="font-size:0.68rem; color:var(--text-secondary); margin-top:8px; text-align:center;">' +
                    (isKo ? '출금 최소 $100 · 수수료는 실행 시 안내됩니다' : 'Min payout $100 · fees shown at execution') +
                '</div>' +
            '</div>' +

            '<div id="payout-requests-container" style="display:none; margin-bottom:20px;"></div>'
 
            // Transaction filter tabs
            '<div class="card">' +
                '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px;">' +
                    '<div class="section-title" style="margin:0;">' + t('transactionHistory') + '</div>' +
                    '<select id="wallet-tx-filter" onchange="filterWalletTx()" style="background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; padding:4px 8px; font-size:0.75rem;">' +
                        '<option value="ALL">' + (isKo ? '전체' : 'All') + '</option>' +
                        '<option value="EARNINGS">' + (isKo ? '수익' : 'Earnings') + '</option>' +
                        '<option value="PURCHASE">' + (isKo ? '구매' : 'Purchase') + '</option>' +
                        '<option value="COIN_AIRDROP">' + (isKo ? '코인 에어드롭' : 'Coin Airdrop') + '</option>' +
                        '<option value="COMMISSION">' + (isKo ? '추천 수당' : 'Sponsoring Comm.') + '</option>' +
                        '<option value="DAILY_DIVIDEND">' + (isKo ? '일일 배당' : 'Daily Dividend') + '</option>' +
                        '<option value="RANK_BONUS">' + (isKo ? '직급 수당' : 'Rank Bonus') + '</option>' +
                        '<option value="PAYOUT">' + (isKo ? '출금' : 'Payouts') + '</option>' +
                    '</select>' +
                '</div>' +
                '<div id="wallet-tx-list" style="margin-top:10px;"></div>' +
            '</div>';
        c.innerHTML = walletHtml;
        renderPayoutRequests();
 
        // Store transactions for filtering
        window._walletTxns = txns;
        window._todayTxns = todayTxns;
        renderWalletTxList(txns);
        // Ensure renderUsdtWallet is available (defined in usdt_wallet.js)
        if (typeof window.renderUsdtWallet === 'function') {
            window.renderUsdtWallet(c);
        } else {
            console.warn('renderUsdtWallet not yet available, retrying...');
            setTimeout(() => {
                if (typeof window.renderUsdtWallet === 'function') {
                    window.renderUsdtWallet(c);
                } else {
                    console.error('renderUsdtWallet still not available');
                }
            }, 100);
        }
    } catch (e) { 
        console.error('Wallet error:', e);
        showToast(t('unableToLoadWallet')); 
    }
};

window.toggleTodayDetail = async function(filter) {
    const panel = document.getElementById('today-detail-panel');
    if (!panel) return;
    const isKo = state.currentLang === 'ko';
    const allTxns = (window._walletTxns || []).filter(tx =>
        ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS', 'AGENT_FEE_INCOME',
         'COMMISSION_REVERSAL', 'DAILY_DIVIDEND_REVERSAL', 'RANK_BONUS_REVERSAL', 'CENTER_BONUS_REVERSAL', 'BRANCH_BONUS_REVERSAL'].includes(tx.tx_type)
    );

    // Toggle visibility
    if (panel.style.display !== 'none' && panel.dataset.activeFilter === filter) {
        panel.style.display = 'none';
        return;
    }

    let filtered;
    let title;
    let borderColor;
    let todayAmt = 0;
    if (filter === 'all') {
        filtered = allTxns;
        title = isKo ? '전체 수익 내역' : 'All Income History';
        borderColor = 'rgba(76,175,80,0.3)';
        todayAmt = window._todayDividend || 0;
    } else if (filter === 'daily') {
        filtered = allTxns.filter(tx => tx.tx_type === 'DAILY_DIVIDEND' || tx.tx_type === 'DAILY_DIVIDEND_REVERSAL');
        title = isKo ? '데일리 수당 내역' : 'Daily Bonus History';
        borderColor = 'rgba(255,215,0,0.3)';
        todayAmt = window._todayDailyBonus || 0;
    } else if (filter === 'comm') {
        filtered = allTxns.filter(tx => tx.tx_type === 'COMMISSION' || tx.tx_type === 'COMMISSION_REVERSAL');
        title = isKo ? '추천 수당 내역' : 'Sponsor Commission History';
        borderColor = 'rgba(59,130,246,0.3)';
        todayAmt = window._todayCommission || 0;
    } else if (filter === 'rank') {
        filtered = allTxns.filter(tx => tx.tx_type === 'RANK_BONUS' || tx.tx_type === 'RANK_BONUS_REVERSAL');
        title = isKo ? '직급 배당 내역' : "Ranker's Bonus History";
        borderColor = 'rgba(168,85,247,0.3)';
        todayAmt = window._todayRankBonus || 0;
    }

    let html = `<div class="card" style="border:1px solid ${borderColor}; animation: fadeIn 0.3s ease;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div class="section-title" style="margin:0; font-size:0.85rem;">${title}</div>
            <button class="icon-btn" style="font-size:0.8rem; padding:4px 8px;" onclick="document.getElementById('today-detail-panel').style.display='none'">✕</button>
        </div>`;

    // Today's earnings sub-banner
    if (todayAmt > 0) {
        html += `<div style="background:rgba(76,175,80,0.08); border:1px solid rgba(76,175,80,0.2); border-radius:8px; padding:8px 14px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center;">
            <div style="font-size:0.7rem; color:var(--text-secondary);">🗓️ ${isKo ? '오늘 수익' : "Today's Earnings"}</div>
            <div style="font-size:0.9rem; font-weight:700; color:var(--accent-green);">+$${fmt(todayAmt)}</div>
        </div>`;
    }

    if (filtered.length === 0) {
        html += `<div style="text-align:center; color:var(--text-secondary); padding:15px; font-size:0.8rem;">${isKo ? '거래 내역이 없습니다' : 'No transactions yet'}</div>`;
    } else {
        html += '<div style="display:flex; flex-direction:column; gap:6px; max-height:300px; overflow-y:auto;">';
        filtered.forEach(tx => {
            const info = txIcon(tx.tx_type);
            const isNeg = tx.amount < 0;
            const amtColor = isNeg ? 'var(--accent-red)' : 'var(--accent-green)';
            const sign = isNeg ? '-' : '+';
            const dateStr = new Date(tx.created_at).toLocaleDateString();
            html += `<div style="display:flex; justify-content:space-between; align-items:center; padding:10px; background:rgba(255,255,255,0.02); border-radius:8px; border:1px solid rgba(255,255,255,0.05);">
                <div style="display:flex; align-items:center; gap:8px; flex:1; min-width:0;">
                    <div class="tx-icon ${info.cls}" style="width:28px; height:28px; font-size:0.85rem;">${info.icon}</div>
                    <div style="min-width:0; flex:1;">
                        <div style="font-weight:600; font-size:0.8rem;">${txLabel(tx.tx_type)}</div>
                        <div style="font-size:0.6rem; color:var(--text-secondary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:200px;" title="${tx.description || ''}">${tx.description || ''}</div>
                    </div>
                </div>
                <div style="text-align:right; margin-left:8px;">
                    <div style="font-weight:700; color:${amtColor}; white-space:nowrap; font-size:0.85rem;">${sign}$${fmt(Math.abs(tx.amount), 2)}</div>
                    <div style="font-size:0.55rem; color:var(--text-secondary);">${dateStr}</div>
                </div>
            </div>`;
        });
        html += '</div>';
    }
    
    if (filter === 'comm') {
        html += `<div style="margin-top:15px; padding-top:15px; border-top:1px solid rgba(255,255,255,0.1);">
            <div class="section-title" style="margin:0 0 10px 0; font-size:0.85rem; color:#3b82f6;">${isKo ? '나의 추천 회원' : 'My Sponsoring Members'} <span id="sponsored-members-count" style="font-size:0.7rem; color:var(--text-secondary); font-weight:normal;"></span></div>
            <div id="sponsored-members-list" style="display:flex; flex-direction:column; gap:6px; max-height:200px; overflow-y:auto;">
                <div style="text-align:center; padding:10px; color:var(--text-secondary); font-size:0.75rem;">Loading...</div>
            </div>
        </div>`;
    }

    html += '</div>';

    panel.innerHTML = html;
    panel.style.display = 'block';
    panel.dataset.activeFilter = filter;
    
    if (filter === 'comm') {
        try {
            const members = await api.getSponsoredMembers();
            document.getElementById('sponsored-members-count').innerText = `(Total: ${members.length})`;
            let mHtml = '';
            if (members.length === 0) {
                mHtml = `<div style="text-align:center; padding:10px; color:var(--text-secondary); font-size:0.75rem;">${isKo ? '추천한 회원이 없습니다.' : 'No sponsored members found.'}</div>`;
            } else {
                members.forEach(m => {
                    const dateStr = m.sponsored_date ? new Date(m.sponsored_date).toLocaleDateString() : 'N/A';
                    mHtml += `<div style="display:flex; justify-content:space-between; align-items:center; padding:8px 10px; background:rgba(255,255,255,0.01); border-radius:6px; border:1px solid rgba(255,255,255,0.03);">
                        <div>
                            <div style="font-weight:600; font-size:0.8rem;">${m.name}</div>
                            <div style="font-size:0.65rem; color:var(--text-secondary);">${m.email}</div>
                        </div>
                        <div style="text-align:right;">
                            <div style="font-size:0.7rem; color:var(--accent-gold); font-family:monospace;">${m.telox_id}</div>
                            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:2px;">${dateStr}</div>
                        </div>
                    </div>`;
                });
            }
            document.getElementById('sponsored-members-list').innerHTML = mHtml;
        } catch (e) {
            document.getElementById('sponsored-members-list').innerHTML = `<div style="text-align:center; padding:10px; color:var(--accent-red); font-size:0.75rem;">Failed to load members</div>`;
        }
    }
};

window.filterWalletTx = function() {
    const filter = document.getElementById('wallet-tx-filter').value;
    const txns = window._walletTxns || [];
    let filtered;
    if (filter === 'ALL') {
        filtered = txns;
    } else if (filter === 'EARNINGS') {
        filtered = txns.filter(tx => ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS', 'AGENT_FEE_INCOME'].includes(tx.tx_type));
    } else if (filter === 'PURCHASE') {
        filtered = txns.filter(tx => ['PURCHASE', 'WALLET_PURCHASE', 'AGENT_FEE', 'CASHOUT_COMMISSION'].includes(tx.tx_type));
    } else {
        filtered = txns.filter(tx => tx.tx_type === filter);
    }
    renderWalletTxList(filtered);
};

function renderWalletTxList(txns) {
    const txList = document.getElementById('wallet-tx-list');
    if (!txList) return;
    const isKo = state.currentLang === 'ko';

    const financialTxns = txns.filter(tx => !['LOGIN', 'LOGOUT', 'SIGNUP', 'PASSWORD_RESET'].includes(tx.tx_type));

    if (financialTxns.length === 0) {
        txList.innerHTML = `<div style="text-align:center; color:var(--text-secondary); padding:20px;">${t('noTransactions')}</div>`;
    } else {
        let txHtml = '<div style="display:flex; flex-direction:column; gap:8px;">';
        financialTxns.forEach(tx => {
            const info = txIcon(tx.tx_type);
            const isNegative = tx.amount < 0;
            const isCoins = tx.tx_type === 'COIN_AIRDROP' || tx.tx_type === 'COIN_AIRDROP_REVERSAL';

            let amountDisplay = '';
            if (isCoins) {
                amountDisplay = (isNegative ? '-' : '+') + fmt(Math.abs(tx.amount), 2) + ' Coins';
            } else {
                amountDisplay = (isNegative ? '-' : '+') + '$' + fmt(Math.abs(tx.amount), 2);
            }

            let amountColor = isNegative ? 'var(--accent-red)' : 'var(--accent-green)';
            if (isCoins) amountColor = 'var(--accent-gold)';

            txHtml += `<div class="card" style="padding:12px; margin:0; display:flex; justify-content:space-between; align-items:center;">
                <div style="display:flex; align-items:center; gap:10px; flex:1; min-width:0;">
                    <div class="tx-icon ${info.cls}">${info.icon}</div>
                    <div style="min-width:0; flex:1;">
                        <div style="font-weight:600; font-size:0.85rem;">${txLabel(tx.tx_type)}</div>
                        <div style="font-size:0.68rem; color:var(--text-secondary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:220px;" title="${tx.description || ''}">${tx.description || ''}</div>
                        <div style="font-size:0.65rem; color:var(--text-secondary); margin-top:2px;">${new Date(tx.created_at).toLocaleString()}</div>
                    </div>
                </div>
                <div style="text-align:right; font-weight:700; color:${amountColor}; white-space:nowrap; margin-left:8px;">${amountDisplay}</div>
            </div>`;
        });
        txHtml += '</div>';
        txList.innerHTML = txHtml;
    }
}

window.showWalletRequestPendingModal = function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="max-width:400px; text-align:center;">
            <h2 style="color:var(--accent-gold); display:flex; align-items:center; justify-content:center; gap:8px;">⏳ ${isKo ? '지갑 발급 대기 중' : 'Wallet Request Pending'}</h2>
            <p style="font-size:0.85rem; line-height:1.5; margin:20px 0; color:var(--text-secondary);">
                ${isKo ? 'TeloX 시스템에 신규 지갑 주소 발급을 요청한 상태입니다. 관리자가 주소를 발급하고 승인하면 자동으로 등록되며, 이후 출금이 가능합니다.' : 'You have requested TeloX to issue a new wallet address. Once the admin allocates and approves it, it will be automatically registered to your profile, and you can proceed with your payout.'}
            </p>
            <button class="btn-primary" style="width:100%; padding:15px;" onclick="closeModal()">${isKo ? '확인' : 'Got it'}</button>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

window.showMissingWalletAddressModal = function(amount) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="max-width:400px;">
            <h2 style="color:var(--accent-red); display:flex; align-items:center; gap:8px;">⚠️ ${isKo ? '지갑 주소 없음' : 'Missing Wallet Address'}</h2>
            <p style="font-size:0.85rem; line-height:1.5; margin:15px 0; color:var(--text-secondary);">
                ${isKo ? '출금 수당(USDT)을 수령할 지갑 주소가 필요합니다. 보유하고 계신 외부 거래소(바이낸스, 업비트 등)나 개인 지갑 주소를 직접 등록하시거나, TeloX 시스템에 신규 지갑 발급을 신청하실 수 있습니다.' : 'A USDT TRC-20 wallet address is required to receive your payouts. You can register your own external wallet address (Binance, Upbit, Bithumb, Trust Wallet, etc.), or request TeloX to issue a new personal wallet for you.'}
            </p>
            <div style="margin-bottom:20px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px;">${isKo ? '1. 본인 소유 외부 지갑 주소 등록' : '1. Register Your External Wallet'}</label>
                <input type="text" id="new-usdt-address" placeholder="T..." style="width:100%; font-size:0.95rem; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                <div style="font-size:0.7rem; color:var(--text-secondary); margin-top:8px;">* ${isKo ? '반드시 T로 시작하는 34자리 TRC-20 주소여야 합니다.' : 'Must be a 34-character TRC-20 address starting with T.'}</div>
            </div>
            <button class="btn-primary" style="width:100%; padding:15px; margin-bottom:12px;" onclick="saveUsdtAddressAndRetry(${amount})">${isKo ? '외부 지갑 주소 등록 및 계속' : 'Register External Wallet & Continue'}</button>
            <div style="background:linear-gradient(90deg,#c78b4a,#f0b90b);border:1px solid rgba(255,255,255,0.2);border-radius:8px;padding:10px 12px;margin:12px 0 8px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
                <div style="display:flex;align-items:center;gap:8px;flex:1;min-width:220px;">
                    <div>
                        <div style="font-size:0.7rem;color:rgba(0,0,0,0.8);margin-top:1px;">${isKo ? '$110 지갑(수수료 $10 + 가스 $50 + USDT $50) — 현금 우선, 기존 회원 무료 재발급' : '$110 wallet (fee $10 + gas $50 + USDT $50 credit) — cash-first, free re-issue'}</div>
                    </div>
                </div>
            </div>
            <div style="text-align:center; margin-bottom:8px; color:var(--text-secondary); font-size:0.8rem; font-weight:600;">— ${isKo ? '또는' : 'OR'} —</div>
            <button class="btn-outline" style="width:100%; padding:15px; border-color:var(--accent-gold); color:var(--accent-gold);" onclick="requestWalletAllocation(${amount})">${isKo ? '2. TeloX 전용 온체인 지갑 발급 요청' : '2. Request TeloX System Wallet'}</button>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

window.requestWalletAllocation = async function(amount, useDepositMethod) {
    const isKo = state.currentLang === 'ko';
    try {
        const resp = await apiCall('/api/profile/request-wallet-address', 'POST', {});
        if (resp && resp.usdt_wallet_status === 'REQUESTED') {
            state.user.usdt_wallet_status = 'REQUESTED';
            window.showWalletIssuancePaymentModal(resp.corporate_wallet_address || null, resp.external_from_address || '');
            return;
        }
        if (resp && resp.replaced) {
            window.showWalletReplacedModal('TRC-20', resp);
        } else {
            showToast(isKo ? '지갑이 자동으로 발급되었습니다!' : 'Wallet has been automatically issued!');
        }
        if (state.user) {
            state.user.usdt_deposit_address = resp.deposit_address;
            state.user.usdt_wallet_address = resp.deposit_address;
            state.user.usdt_wallet_status = resp.usdt_wallet_status || 'APPROVED';
            state.user.usdt_derivation_index = resp.derivation_index;
        }
        window.renderProfile();
    } catch (e) {
        const msg = e.message || '';
        if (msg.indexOf('external') !== -1) {
            window.showWalletIssuancePaymentModal();
        } else {
            showToast(msg);
        }
    }
};

window.showDepositOptionModal = function(amount) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop" onclick="if(event.target===this) closeModal()"><div class="modal-content" style="max-width:420px;"><h2 style="display:flex;align-items:center;gap:8px;">💳 ' + (isKo ? 'USDT 지갑 발급 방법 선택' : 'Choose Wallet Issuance Method') + '</h2><p style="font-size:0.85rem;color:var(--text-secondary);margin:15px 0;line-height:1.5;">' + (isKo ? '지갑 비용은 <strong>\$110.00</strong>이며, 현금 지갑 잔액이 먼저 차감된 후 부족분만 외부 입금하시면 됩니다.' : 'Your wallet costs <strong>\$110.00</strong> (\$10 fee + \$50 on-chain gas + \$50 USDT credit). Your Cash Wallet is applied first; only the shortfall needs an external deposit.') + '</p><div style="margin-bottom:15px;"><div style="background:rgba(255,215,0,0.06);border:1px solid rgba(255,215,0,0.2);border-radius:10px;padding:15px;margin-bottom:10px;cursor:pointer;" onclick="closeModal();requestWalletAllocation(\' + amount + \', true)"><div style="font-weight:700;font-size:0.9rem;color:var(--accent-gold);margin-bottom:4px;">💰 ' + (isKo ? '\$110 지갑 발급 (현금 우선 + 부족분 외부 입금)' : 'Issue \$110 Wallet (cash-first + external shortfall)') + '</div><div style="font-size:0.75rem;color:var(--text-secondary);">' + (isKo ? '현금 지갑 잔액을 먼저 차감하고, 부족분만 외부 지갑에서 회사 지갑으로 보내면 관리자가 확인 후 지갑을 발급합니다. (\$10 수수료 + \$50 가스 + \$50 USDT 충전)' : 'Cash Wallet is deducted first; you send only the remaining shortfall as USDT to the corporate wallet; admin verifies and issues. (\$10 fee + \$50 gas + \$50 USDT credit)') + '</div></div><div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.1);border-radius:10px;padding:15px;cursor:pointer;" onclick="closeModal()"><div style="font-weight:700;font-size:0.9rem;margin-bottom:4px;">🔗 ' + (isKo ? '외부 지갑 직접 등록' : 'Register External Wallet') + '</div><div style="font-size:0.75rem;color:var(--text-secondary);">' + (isKo ? '본인 소유의 외부 TRC-20 지갑 주소를 직접 등록하여 사용할 수 있습니다.' : 'Use your own external TRC-20 wallet by registering it directly.') + '</div></div></div><button class="modal-close" onclick="closeModal()">&times;</button></div></div>';
    m.classList.remove('hidden');
};

window.showDepositInstructions = function(result) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop" onclick="if(event.target===this) closeModal()"><div class="modal-content" style="max-width:420px;"><h2 style="display:flex;align-items:center;gap:8px;">📋 ' + (isKo ? '입금 안내' : 'Deposit Instructions') + '</h2><div style="background:rgba(255,215,0,0.06);border:1px solid rgba(255,215,0,0.2);border-radius:12px;padding:18px;margin:15px 0;"><div style="font-size:0.75rem;color:var(--text-secondary);margin-bottom:6px;">' + (isKo ? '입금할 주소 (TRC-20)' : 'Send USDT to (TRC-20)') + '</div><div style="font-family:monospace;font-size:0.8rem;word-break:break-all;background:var(--bg-tertiary);padding:12px;border-radius:8px;margin-bottom:10px;color:var(--accent-gold);font-weight:700;letter-spacing:0.5px;">' + result.corporate_wallet + '</div><button class="btn-outline" style="width:100%;padding:8px;font-size:0.75rem;" onclick="navigator.clipboard.writeText(\'\' + result.corporate_wallet + \'\'\);showToast(\'\' + (isKo ? \'복사되었습니다\' : \'Copied\') + \'\'\)">📋 ' + (isKo ? '주소 복사' : 'Copy Address') + '</button></div><div style="background:rgba(76,175,80,0.06);border:1px solid rgba(76,175,80,0.2);border-radius:10px;padding:15px;margin-bottom:15px;"><div style="display:flex;justify-content:space-between;margin-bottom:6px;"><span style="font-size:0.75rem;color:var(--text-secondary);">' + (isKo ? '입금 금액' : 'Amount') + '</span><span style="font-weight:800;font-size:1rem;color:var(--accent-green);">\$110 USDT</span></div><div style="display:flex;justify-content:space-between;margin-bottom:6px;"><span style="font-size:0.75rem;color:var(--text-secondary);">' + (isKo ? '네트워크' : 'Network') + '</span><span style="font-weight:600;font-size:0.85rem;">TRC-20</span></div><div style="display:flex;justify-content:space-between;"><span style="font-size:0.75rem;color:var(--text-secondary);">' + (isKo ? '내 지갑 주소' : 'Your Wallet') + '</span><span style="font-weight:600;font-size:0.7rem;font-family:monospace;">' + result.deposit_address + '</span></div></div><div style="font-size:0.75rem;color:var(--text-secondary);margin-bottom:15px;line-height:1.5;">' + (isKo ? '⚠️ 입금 확인 후 관리자가 지갑을 활성화합니다. 영업시간 내 1-2시간 소요될 수 있습니다.' : '⚠️ After deposit, an admin will verify and activate your wallet (1-2 hours during business hours).') + '</div><div style="display:flex;gap:8px;"><button class="btn-primary" style="flex:1;padding:12px;" onclick="closeModal();showToast(\'\' + (isKo ? \'입금 완료 후 관리자 확인을 기다려주세요.\' : \'Deposit received. Waiting for admin confirmation.\') + \'\'\)">✅ ' + (isKo ? '입금 완료' : 'Deposit Done') + '</button><button class="modal-close" onclick="closeModal()">&times;</button></div></div></div>';
    m.classList.remove('hidden');

    // Update user state
    if (state.user) {
        state.user.usdt_deposit_address = result.deposit_address;
        state.user.usdt_wallet_address = result.deposit_address;
        state.user.usdt_wallet_status = 'PENDING_DEPOSIT';
        state.user.usdt_derivation_index = result.derivation_index;
    }
    window.renderProfile();
};


window.updatePayoutPreview = function(pct) {
    const amt = parseFloat(document.getElementById('payout-amount').value) || 0;
    const gross = (amt / (1 - pct / 100)).toFixed(2);
    const fee = (gross - amt).toFixed(2);
    const gEl = document.getElementById('preview-gross');
    const fEl = document.getElementById('preview-fee');
    const nEl = document.getElementById('preview-net');
    if (gEl) gEl.textContent = '$' + gross;
    if (fEl) fEl.textContent = '-$' + fee;
    if (nEl) nEl.textContent = '$' + amt.toFixed(2);
};

window.requestPayout = async function(available) {
    const isKo = state.currentLang === 'ko';
    const cleanAvailable = Math.max(0, Math.floor(available * 100) / 100);
    
    // Ensure we have the latest user data with wallet info
    if (!state.user || !state.user.usdt_wallet_address) {
        await fetchCurrentUser();
    }
    // If member has approved on-chain wallet but no payout address, auto-use deposit address
    const hasOnchain = state.user && state.user.usdt_deposit_address && (state.user.usdt_wallet_status === 'APPROVED' || state.user.usdt_wallet_status === 'approved' || state.user.usdt_wallet_status === 'PENDING_DEPOSIT');
    if (hasOnchain && (!state.user.usdt_wallet_address || !state.user.usdt_wallet_address.trim())) {
        state.user.usdt_wallet_address = state.user.usdt_deposit_address;
    }
    const hasWallet = state.user && state.user.usdt_wallet_address && state.user.usdt_wallet_address.trim();

    if (!hasWallet) {
        const m = document.getElementById('modal-container');
        m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:420px;">
                <h2 style="color:var(--accent-gold);">${isKo ? '출금 신청' : 'Request Payout'}</h2>
                <div style="background:rgba(255,183,77,0.08); border:1px solid rgba(255,183,77,0.3); border-radius:8px; padding:16px; margin:20px 0; text-align:center;">
                    <div style="font-size:1.2rem; margin-bottom:10px;">✋</div>
                    <div style="font-size:0.9rem; font-weight:600; color:var(--text-primary); margin-bottom:8px;">${isKo ? 'USDT 지갑 주소가 필요합니다' : 'USDT Wallet Address Required'}</div>
                    <div style="font-size:0.75rem; color:var(--text-secondary); line-height:1.5; margin-bottom:15px;">
                        ${isKo
                            ? '출금을 신청하려면 먼저 USDT TRC-20 지갑 주소를 등록해야 합니다. 지갑 주소를 등록하면 8% 수수료로 자동 USDT 출금이 즉시 처리됩니다.'
                            : 'You need to register a USDT TRC-20 wallet address first. Once registered, your payout will be processed automatically with an 8% fee — no admin approval needed.'}
                    </div>
                    <button class="btn-primary" style="width:100%; padding:12px;" onclick="closeModal(); showMissingWalletAddressModal(${cleanAvailable})">
                    </button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
        m.classList.remove('hidden');
        return;
    }

    const m = document.getElementById('modal-container');
    const pct = 8;
    const gross = (cleanAvailable / (1 - pct / 100)).toFixed(2);
    const fee = (gross - cleanAvailable).toFixed(2);

    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="max-width:440px;">
            <h2 style="color:var(--accent-gold); margin-bottom:4px;">${isKo ? '출금 신청' : 'Request Payout'}</h2>

            <div style="background:rgba(59,130,246,0.08); border:1px solid rgba(59,130,246,0.3); border-radius:8px; padding:12px; font-size:0.75rem; text-align:left; line-height:1.5; margin-bottom:15px; color:var(--text-secondary);">
                ℹ️ ${isKo
                    ? `출금 신청 시 등록된 지갑(<span style="color:var(--accent-gold); font-family:monospace;">${state.user.usdt_wallet_address}</span>)으로 <strong>USDT(TRC-20)</strong>가 자동 송금됩니다.`
                    : `Your payout will be sent as <strong>USDT (TRC-20)</strong> to your registered wallet (<span style="color:var(--accent-gold); font-family:monospace;">${state.user.usdt_wallet_address}</span>).`}
            </div>

            <div style="margin:15px 0; text-align:center;">
                <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${isKo ? '출금 가능 금액' : 'Available Balance'}</div>
                <div style="font-size:1.5rem; font-weight:800; color:var(--accent-gold);">$${fmt(cleanAvailable)}</div>
            </div>
            <div style="margin-bottom:15px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:6px; text-align:left;">${isKo ? '신청 금액' : 'Request Amount'}</label>
                <input type="number" id="payout-amount" value="${cleanAvailable}" step="0.01" min="0.01" oninput="updatePayoutPreview(${pct})" style="width:100%; font-size:1.2rem; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <div style="background:var(--bg-tertiary); border-radius:8px; padding:12px; margin-bottom:15px; font-size:0.75rem; line-height:1.6;">
                <table style="width:100%; border-collapse:collapse;">
                    <tr><td style="color:var(--text-secondary); padding:4px 0;">${isKo ? '요청 금액' : 'Request Amount'}</td><td style="text-align:right; color:var(--text-primary);" id="preview-gross">$${gross}</td></tr>
                    <tr><td style="color:var(--text-secondary); padding:4px 0;">${isKo ? '수수료' : 'Fee'} (${pct}%)</td><td style="text-align:right; color:var(--accent-red);" id="preview-fee">-$${fee}</td></tr>
                    <tr><td style="color:var(--text-secondary); padding:4px 0;">${isKo ? '예상 처리 시간' : 'Processing Time'}</td><td style="text-align:right; color:var(--accent-green); font-weight:600;">${isKo ? '즉시 (자동 출금)' : 'Instant (auto-payout)'}</td></tr>
                    <tr><td style="color:var(--text-secondary); padding:4px 0; border-top:1px solid var(--border-light); padding-top:8px;">${isKo ? '최종 수령액' : 'Net You Receive'}</td><td style="text-align:right; color:var(--accent-gold); font-weight:700; font-size:1rem; border-top:1px solid var(--border-light); padding-top:8px;" id="preview-net">$${fmt(cleanAvailable)}</td></tr>
                </table>
            </div>
            <div style="font-size:0.7rem; color:var(--text-secondary); text-align:left; margin-bottom:12px; line-height:1.4;">
                📋 ${isKo
                    ? '출금 내역은 알림 센터에서 확인할 수 있습니다. 회사 USDT 잔액이 부족한 경우 자동으로 대기 상태가 되며, 잔액 충전 후 자동 처리됩니다.'
                    : 'Payout status will be available in your Notification Center. If company USDT balance is low, your request will queue and auto-process when funds are available.'}
            </div>
            <label style="display:flex; align-items:flex-start; gap:8px; margin-bottom:15px; cursor:pointer; font-size:0.75rem; color:var(--text-secondary); text-align:left; line-height:1.4;">
                <input type="checkbox" id="payout-agree" onchange="document.getElementById('payout-submit-btn').disabled = !this.checked;" style="margin-top:2px; width:16px; height:16px; accent-color:var(--accent-gold);">
                <span>${isKo
                    ? `위 내용을 확인하였으며, 8% 수수료 및 즉시 USDT 자동 출금 조건에 동의합니다.`
                    : `I confirm and agree to the 8% fee and instant auto-USDT payout terms.`}
                </span>
            </label>
            <button id="payout-submit-btn" class="btn-primary" style="width:100%; padding:15px;" disabled onclick="submitPayoutRequest()">${isKo ? '신청하기' : 'Submit Request'}</button>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

window.isValidTRC20Address = function(address) {
    if (!address || typeof address !== 'string') return false;
    const clean = address.trim();
    if (clean.length !== 34) return false;
    if (clean[0] !== 'T') return false;
    const base58Regex = /^[1-9A-HJ-NP-Za-km-z]{33}$/;
    return base58Regex.test(clean.substring(1));
};

window.submitPayoutRequest = async function() {
    const isKo = state.currentLang === 'ko';
    const agree = document.getElementById('payout-agree');
    if (!agree || !agree.checked) {
        return showToast(isKo ? '약관에 동의해주세요.' : 'Please agree to the terms.');
    }
    let amount = parseFloat(document.getElementById('payout-amount').value);
    if (isNaN(amount) || amount <= 0) return showToast(isKo ? '올바른 금액을 입력하세요.' : 'Please enter a valid amount');
    
    amount = Math.floor(amount * 100) / 100;
    
    if (amount < 100) {
        return showToast(isKo ? '최소 출금 요청 금액은 $100입니다.' : 'Minimum payout request is $100');
    }
    
    const hasOnchainWallet = state.user.usdt_deposit_address && (state.user.usdt_wallet_status === 'APPROVED' || state.user.usdt_wallet_status === 'approved' || state.user.usdt_wallet_status === 'PENDING_DEPOSIT');
    if (hasOnchainWallet && (!state.user.usdt_wallet_address || !state.user.usdt_wallet_address.trim())) {
        if (state.user.usdt_wallet_status === 'REQUESTED') {
            window.showWalletRequestPendingModal();
        } else {
            window.showMissingWalletAddressModal(amount);
        }
        return;
    }

    try {
        await api.requestPayout(amount);
        showToast(isKo ? '출금 신청이 성공적으로 접수되었습니다!' : 'Payout request submitted successfully!');
        closeModal();
        
        await window.fetchCurrentUser();
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message);
    }
};

window.saveUsdtAddressAndRetry = async function(amount) {
    const isKo = state.currentLang === 'ko';
    const address = document.getElementById('new-usdt-address').value.trim();
    
    if (!window.isValidTRC20Address(address)) {
        showToast(isKo ? '올바른 USDT TRC20 지갑 주소를 입력해주세요.' : 'Please enter a valid USDT TRC20 wallet address.');
        return;
    }
    
    try {
        await apiCall('/api/profile/wallet-address', 'PUT', { usdt_wallet_address: address });
        showToast(isKo ? '지갑 주소가 성공적으로 등록되었습니다!' : 'Wallet address registered successfully!');
        
        await window.fetchCurrentUser();
        const u = await api.getWalletSummary();
        state.walletSummary = u;
        
        requestPayout(u.paying_out_available);
        
        // Optionally set the input value back to the previous attempt
        setTimeout(() => {
            const input = document.getElementById('payout-amount');
            if(input) input.value = amount;
        }, 50);
    } catch (e) {
        showToast(e.message);
    }
};


async function renderPayoutRequests() {
    const container = document.getElementById('payout-requests-container');
    if (!container) return;
    try {
        const reqs = await apiCall('/api/wallet/payout-requests');
        if (!reqs || reqs.length === 0) return;
        
        let html = '<div class="card"><div class="section-title">My Payout Requests</div><div style="display:flex; flex-direction:column; gap:8px; margin-top:10px;">';
        reqs.forEach(r => {
            const statusColor = r.status === 'PAID' || r.status === 'COMPLETED' ? 'var(--accent-green)' : (r.status === 'REJECTED' ? 'var(--accent-red)' : 'var(--accent-gold)');
            html += `<div style="display:flex; justify-content:space-between; align-items:center; padding:10px; background:rgba(255,255,255,0.03); border-radius:8px; border:1px solid rgba(255,255,255,0.05);">
                <div>
                    <div style="font-weight:600; font-size:0.9rem;">$${fmt(r.amount)}</div>
                    <div style="font-size:0.7rem; color:var(--text-secondary)">${new Date(r.requested_at).toLocaleString()}</div>
                </div>
                <div style="color:${statusColor}; font-size:0.7rem; font-weight:700; border:1px solid ${statusColor}; padding:2px 6px; border-radius:4px;">${r.status}</div>
            </div>`;
        });
        html += '</div></div>';
        container.innerHTML = html;
    } catch (e) { console.error('Payout reqs error:', e); }
}

function txIcon(type) { 
    switch (type) { 
        case 'PURCHASE':
        case 'WALLET_PURCHASE': return { icon: '🛒', cls: 'purchase' }; 
        case 'AGENT_FEE': return { icon: '💼', cls: 'purchase' };
        case 'CASHOUT_COMMISSION': return { icon: '💸', cls: 'purchase' };
        case 'POINTS_EARNED': return { icon: '⭐', cls: 'points' }; 
        case 'COIN_AIRDROP': return { icon: '🪙', cls: 'commission' }; 
        case 'DAILY_DIVIDEND': return { icon: '💎', cls: 'commission' };
        case 'COMMISSION': 
        case 'DIVIDEND': 
        case 'SPONSOR_REWARD': 
        case 'CENTER_BONUS': 
        case 'BRANCH_BONUS': 
        case 'AGENT_FEE_INCOME': 
        case 'DAILY_INCENTIVE_POOL': 
        case 'DAILY_BONUS':
        case 'RANK_BONUS': return { icon: '💰', cls: 'commission' }; 
        case 'EARNING_CAP_REACHED': return { icon: '⚠️', cls: 'purchase' };
        case 'CYCLE_RESET': return { icon: '🔄', cls: 'commission' };
        case 'PURCHASE_REVERSAL':
        case 'COMMISSION_REVERSAL':
        case 'DAILY_DIVIDEND_REVERSAL':
        case 'COIN_AIRDROP_REVERSAL':
        case 'RANK_BONUS_REVERSAL':
        case 'CENTER_BONUS_REVERSAL':
        case 'BRANCH_BONUS_REVERSAL': return { icon: '↩️', cls: 'purchase' };
        case 'ORDER_CANCELLED': return { icon: '🚫', cls: 'purchase' };
        case 'WALLET_REFUND': return { icon: '🔄', cls: 'commission' };
        case 'PAYOUT': return { icon: '💸', cls: 'purchase' };
        case 'LOGIN': 
        case 'LOGOUT': return { icon: '👤', cls: 'login' }; 
        default: return { icon: '📋', cls: 'other' } 
    } 
}

function txLabel(type) { 
    const isKo = state.currentLang === 'ko';
    switch (type) { 
        case 'PURCHASE': return isKo ? '구매' : 'Purchase'; 
        case 'WALLET_PURCHASE': return isKo ? '월렛 재구매' : 'Wallet Repurchase';
        case 'AGENT_FEE': return isKo ? '센터 운영비' : 'Center Operational Cost';
        case 'CASHOUT_COMMISSION': return isKo ? '출금 수수료' : 'Wallet Cashout Commission';
        case 'POINTS_EARNED': return isKo ? '포인트 적립' : 'Points Earned'; 
        case 'COIN_AIRDROP': return isKo ? 'TeloX 코인 에어드롭' : 'TeloX Coin Airdrop'; 
        case 'COMMISSION': return isKo ? '추천 수당 (10%)' : 'Sponsoring Commission (10%)'; 
        case 'DAILY_DIVIDEND': return isKo ? '일일 배당 (30%)' : 'Daily Dividend (30%)';
        case 'DIVIDEND': return isKo ? '배당금' : 'Dividend'; 
        case 'SPONSOR_REWARD': return isKo ? '추천인 보상' : 'Sponsor Reward'; 
        case 'CENTER_BONUS': return isKo ? '센터 보너스 (3%)' : 'Center Bonus (3%)'; 
        case 'BRANCH_BONUS': return isKo ? '지사 보너스 (2%)' : 'Branch Bonus (2%)'; 
        case 'AGENT_FEE_INCOME': return isKo ? '센터 운영 수익' : 'Center Operational Cost Income'; 
        case 'DAILY_INCENTIVE_POOL': return isKo ? '일일 인센티브' : 'Daily Incentive Pool'; 
        case 'DAILY_BONUS': return isKo ? '데일리 수당' : 'Daily Bonus';
        case 'RANK_BONUS': return isKo ? '직급 보너스' : 'Rank Bonus'; 
        case 'EARNING_CAP_REACHED': return isKo ? '보너스 수령 한도(Cap) 도달' : 'Earning Cap Reached';
        case 'CYCLE_RESET': return isKo ? '보너스 사이클 갱신 완료' : 'Earning Cycle Renewed';
        case 'PURCHASE_REVERSAL': return isKo ? '구매 취소' : 'Purchase Cancelled';
        case 'COMMISSION_REVERSAL': return isKo ? '추천 수당 취소' : 'Sponsor Commission Cancelled';
        case 'DAILY_DIVIDEND_REVERSAL': return isKo ? '일일 배당 취소' : 'Daily Dividend Cancelled';
        case 'COIN_AIRDROP_REVERSAL': return isKo ? '코인 에어드롭 취소' : 'Coin Airdrop Cancelled';
        case 'RANK_BONUS_REVERSAL': return isKo ? '직급 수당 취소' : 'Rank Bonus Cancelled';
        case 'CENTER_BONUS_REVERSAL': return isKo ? '센터 보너스 취소' : 'Center Bonus Cancelled';
        case 'BRANCH_BONUS_REVERSAL': return isKo ? '지사 보너스 취소' : 'Branch Bonus Cancelled';
        case 'ORDER_CANCELLED': return isKo ? '주문 취소됨' : 'Order Cancelled';
        case 'WALLET_REFUND': return isKo ? '월렛 환불' : 'Wallet Refund';
        case 'PAYOUT': return isKo ? '출금' : 'Payout';
        case 'LOGIN': return isKo ? '로그인' : 'Login';
        case 'LOGOUT': return isKo ? '로그아웃' : 'Logout';
        case 'SIGNUP': return isKo ? '가입' : 'Sign Up';
        case 'PASSWORD_RESET': return isKo ? '비밀번호 재설정' : 'Password Reset';
        default: return type;
    }
}

window.showPurchaseHistory = async function(onlyCurrentCycle = false) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    const u = state.walletSummary || {};

    try {
        // Get all orders from the server
        const orders = await apiCall('/api/orders');
        const allOrders = orders.filter(o => ['COMPLETED', 'CANCELLED'].includes(o.status));

        // Separate completed and cancelled orders
        const completedOrders = allOrders.filter(o => o.status === 'COMPLETED');
        const cancelledOrders = allOrders.filter(o => o.status === 'CANCELLED');

        let displayOrders = [];
        let totalVal = 0;
        let cancelledVal = 0;

        cancelledOrders.forEach(o => {
            cancelledVal += Math.abs(o.total_amount);
        });

        if (onlyCurrentCycle) {
            let targetSum = parseFloat(u.current_cycle_sales || 0);
            let runningSum = 0;
            const sortedCompleted = completedOrders
                .sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
            
            for (const o of sortedCompleted) {
                if (runningSum < targetSum) {
                    displayOrders.push(o);
                    runningSum += Math.abs(parseFloat(o.total_amount || 0));
                } else {
                    break;
                }
            }
            totalVal = targetSum;
        } else {
            displayOrders = completedOrders;
            completedOrders.forEach(o => {
                totalVal += Math.abs(o.total_amount);
            });
        }

        const title = onlyCurrentCycle 
            ? `🔄 ${isKo ? '갱신 이후 구매 내역' : 'Active Cycle Purchases'}`
            : `🛒 ${isKo ? '구매 내역' : 'Purchase History'}`;
        const subtitleLabel = onlyCurrentCycle 
            ? (isKo ? '갱신 이후 구매액' : 'Purchase since (re)new')
            : (isKo ? '순 구매액 (Net)' : 'Net Total Purchases');

        let html = `<div class="modal-backdrop" onclick="closeModal()">
            <div class="modal-content" style="max-width:500px;" onclick="event.stopPropagation()">
                <h2>${title}</h2>
                <div style="margin:15px 0; padding:12px; background:var(--bg-tertiary); border-radius:8px;">
                    <div style="font-size:0.8rem; color:var(--text-secondary);">${subtitleLabel}</div>
                    <div style="font-size:1.5rem; font-weight:800; color:var(--accent-red);">$${fmt(totalVal)}</div>
                </div>`;

        // Show cancelled summary banner if there are cancelled orders (Total Purchases only)
        if (!onlyCurrentCycle && cancelledOrders.length > 0) {
            html += `<div style="margin:0 0 12px 0; padding:10px 12px; background:rgba(239,68,68,0.06); border:1px solid rgba(239,68,68,0.15); border-radius:8px; display:flex; justify-content:space-between; align-items:center;">
                <div style="font-size:0.75rem; color:var(--text-secondary);">
                    ${isKo ? `취소된 주문 ${cancelledOrders.length}건` : `${cancelledOrders.length} cancelled order${cancelledOrders.length > 1 ? 's' : ''}`}
                </div>
                <div style="font-size:0.75rem; color:var(--accent-red); font-weight:600;">-$${fmt(cancelledVal)}</div>
            </div>`;
        }

        if (displayOrders.length === 0) {
            html += `<div style="text-align:center; color:var(--text-secondary); padding:30px;">${isKo ? '구매 내역이 없습니다' : 'No purchase history'}</div>`;
        } else {
            // Completed orders section
            html += `<div style="max-height:400px; overflow-y:auto; display:flex; flex-direction:column; gap:8px;">`;
            displayOrders.forEach(o => {
                let itemsDesc = o.items && o.items.length > 0 
                    ? o.items.map(item => `${item.quantity}x ${item.product_name || 'Product'}`).join(', ') 
                    : (isKo ? '제품 구매' : 'Product Purchase');
                
                const shortId = typeof o.id === 'string' ? o.id.substring(0, 8) : String(o.id).substring(0, 8);
                const description = `${itemsDesc} (Order #${shortId})`;

                html += `<div style="display:flex; justify-content:space-between; align-items:center; padding:12px; border-radius:8px; background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.2);">
                    <div style="display:flex; align-items:center; gap:8px;">
                        <div class="tx-icon purchase">🛒</div>
                        <div>
                            <div style="font-weight:600; font-size:0.85rem;">${isKo ? '구매 완료' : 'Purchase Completed'}</div>
                            <div style="font-size:0.68rem; color:var(--text-secondary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:200px;" title="${description}">${description}</div>
                            <div style="font-size:0.7rem; color:var(--text-secondary); margin-top:2px;">${new Date(o.created_at).toLocaleString()}</div>
                        </div>
                    </div>
                    <div style="font-weight:700; color:var(--accent-red); font-size:0.9rem;">$${fmt(Math.abs(o.total_amount))}</div>
                </div>`;
            });

            // Cancelled orders section (Total Purchases modal only)
            if (!onlyCurrentCycle && cancelledOrders.length > 0) {
                html += `<div style="margin-top:12px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08);">
                    <div style="font-size:0.72rem; font-weight:600; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;">
                        ${isKo ? '취소된 주문' : 'Cancelled Orders'}
                    </div>
                </div>`;
                cancelledOrders.forEach(o => {
                    let itemsDesc = o.items && o.items.length > 0 
                        ? o.items.map(item => `${item.quantity}x ${item.product_name || 'Product'}`).join(', ') 
                        : (isKo ? '제품 구매' : 'Product Purchase');
                    
                    const shortId = typeof o.id === 'string' ? o.id.substring(0, 8) : String(o.id).substring(0, 8);
                    const description = isKo ? `[취소됨] ${itemsDesc} (주문 #${shortId})` : `[CANCELLED] ${itemsDesc} (Order #${shortId})`;

                    html += `<div style="display:flex; justify-content:space-between; align-items:center; padding:10px 12px; border-radius:8px; background:rgba(255,255,255,0.02); border:1px dashed rgba(255,255,255,0.08); opacity:0.7;">
                        <div style="display:flex; align-items:center; gap:8px;">
                            <div class="tx-icon purchase">❌</div>
                            <div>
                                <div style="font-weight:600; font-size:0.8rem; color:var(--text-secondary);">${isKo ? '구매 취소됨' : 'Purchase Cancelled'}</div>
                                <div style="font-size:0.65rem; color:var(--text-secondary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:200px;" title="${description}">${description}</div>
                                <div style="font-size:0.65rem; color:var(--text-secondary); margin-top:2px;">${new Date(o.created_at).toLocaleString()}</div>
                            </div>
                        </div>
                        <div style="font-weight:600; color:var(--text-secondary); font-size:0.8rem; text-decoration:line-through;">$${fmt(Math.abs(o.total_amount))}</div>
                    </div>`;
                });
            }

            html += '</div>';
        }

        html += `<button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
        m.innerHTML = html;
        m.classList.remove('hidden');
    } catch (e) {
        console.error('Failed to load purchase history:', e);
        showToast(isKo ? '구매 내역 로드 실패' : 'Failed to load purchase history');
    }
};

window.copyDepositAddress = function() {
    const text = "TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE";
    navigator.clipboard.writeText(text).then(() => {
        showToast(state.currentLang === 'ko' ? '주소가 클립보드에 복사되었습니다!' : 'Address copied to clipboard!');
        const btnText = document.getElementById('copy-btn-text');
        if (btnText) {
            const original = btnText.textContent;
            btnText.textContent = state.currentLang === 'ko' ? '복사됨!' : 'Copied!';
            setTimeout(() => {
                btnText.textContent = original;
            }, 2000);
        }
    }).catch(err => {
        console.error('Failed to copy: ', err);
        showToast('Failed to copy address');
    });
};

window.togglePayoutRequests = function() {
    const el = document.getElementById('payout-requests-container');
    const arrow = document.getElementById('payout-toggle-arrow');
    if (!el) return;
    const show = el.style.display === 'none';
    el.style.display = show ? 'block' : 'none';
    if (arrow) arrow.textContent = show ? '▲' : '▼';
    if (show) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
};

window.scrollToPayoutRequests = function() {
    const el = document.getElementById('payout-requests-container');
    if (el) {
        el.scrollIntoView({ behavior: 'smooth' });
        // Visual cue / highlighting
        const cardChild = el.querySelector('.card');
        if (cardChild) {
            cardChild.style.transition = 'outline 0.3s ease, box-shadow 0.3s ease';
            cardChild.style.outline = '2px solid var(--accent-gold)';
            cardChild.style.boxShadow = '0 0 25px rgba(255,215,0,0.3)';
            setTimeout(() => {
                cardChild.style.outline = 'none';
                cardChild.style.boxShadow = '';
            }, 1500);
        }
    }
};

window.showCashExchangeModal = async function(maxBal) {
    const isKo = state.currentLang === 'ko';
    try { const f = await apiCall('/api/wallet/exchange-fee'); window._cashExFeePct = (f && f.fee_pct != null) ? f.fee_pct : null; } catch (_e) { window._cashExFeePct = null; }
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop" onclick="if(event.target===this) closeModal()">' +
        '<div class="modal-content" style="max-width:420px;">' +
            '<h2 style="color:var(--accent-gold);">🔁 ' + (isKo ? '현금 → USDT 교환' : 'Cash → USDT Exchange') + '</h2>' +
            '<p style="font-size:0.78rem;color:var(--text-secondary);line-height:1.6;margin:12px 0;text-align:left;">' +
                (isKo ? '현금 지갑 잔액을 USDT 지갑 잔액으로 교환합니다. USDT는 즉시 충전되어 제품 구매에 사용할 수 있습니다. 적용 수수료는 하단 실행 버튼에서 확인할 수 있습니다.'
                      : 'Convert your Cash Wallet balance into your USDT wallet balance. USDT is credited instantly and can be used for product purchases. The applicable rate appears on the execute button below.') + '</p>' +
            '<div style="font-size:0.72rem;color:var(--text-secondary);margin-bottom:6px;">' + (isKo ? '교환 가능 금액' : 'Available') + ': <strong>$' + Number(maxBal).toFixed(2) + '</strong></div>' +
            '<input type="number" id="exchange-amount" min="100" step="0.01" value="" placeholder="' + (isKo ? '금액 입력 (최소 $100)' : 'Amount (min $100)') + '" oninput="updateExchangePreview()" style="width:100%;padding:12px;border-radius:8px;border:1px solid var(--border-light);background:var(--bg-tertiary);color:white;font-size:1rem;margin-bottom:10px;">' +
            '<div id="exchange-preview" style="font-size:0.75rem;color:var(--text-secondary);margin-bottom:14px;min-height:18px;"></div>' +
            '<button class="btn-primary" style="width:100%;padding:13px;" onclick="submitCashExchange()">💱 ' + (isKo ? '교환하기' : 'Exchange Now') + '</button>' +
            '<button class="modal-close" onclick="closeModal()">&times;</button>' +
        '</div></div>';
    m.classList.remove('hidden');
};
window.updateExchangePreview = function() {
    const isKo = state.currentLang === 'ko';
    const v = parseFloat((document.getElementById('exchange-amount') || {}).value || 0);
    const el = document.getElementById('exchange-preview');
    if (!el) return;
    if (!v || v <= 0) { el.textContent = ''; return; }
    const pct = (window._cashExFeePct != null) ? window._cashExFeePct : 0;
    const fee = Math.round(v * pct * 100) / 100;
    const pcts = (pct*100).toFixed(pct*100 % 1 ? 2 : 0);
    const net = Math.max(0, v - fee);
    el.innerHTML = '− ' + (isKo ? '수수료' : 'Fee') + ' (' + pcts + '%): "+D+"' + fee.toFixed(2) + ' → <strong style="color:#22c55e;">+' + net.toFixed(2) + ' USDT</strong>';
    const _btn = document.querySelector('#modal-container .btn-primary');
    if (_btn) _btn.textContent = '💱 ' + (isKo ? '교환하기' : 'Exchange Now') + (pct ? ' (' + pcts + '%)' : '');
};
window.submitCashExchange = async function() {
    const isKo = state.currentLang === 'ko';
    const v = parseFloat((document.getElementById('exchange-amount') || {}).value || 0);
    if (!v || v < 100) return showToast(isKo ? '최소 교환 금액은 $100입니다.' : 'Minimum exchange is $100.');
    try {
        const r = await apiCall('/api/wallet/exchange-cash-to-usdt', 'POST', { amount: v });
        if (r && r.fee_pct != null) window._cashExFeePct = r.fee_pct;
        showToast(isKo ? '$' + (r.usdt_credited || 0).toFixed(2) + ' USDT가 충전되었습니다!' : '$' + (r.usdt_credited || 0).toFixed(2) + ' USDT credited!');
        closeModal();
        if (window.fetchCurrentUser) { try { await window.fetchCurrentUser(); } catch (_e) {} }
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message || (isKo ? '교환 실패' : 'Exchange failed'));
    }
};
