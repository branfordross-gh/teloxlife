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
        dividendCardsHtml += `<div class="balance-card" onclick="scrollToPayoutRequests()" style="cursor:pointer; border:1px solid rgba(255,152,0,0.3); background:linear-gradient(135deg, rgba(255,152,0,0.08) 0%, rgba(0,0,0,0) 100%); transition:transform 0.2s, box-shadow 0.2s;" onmouseenter="this.style.transform='translateY(-2px)';this.style.boxShadow='0 8px 25px rgba(255,152,0,0.15)'" onmouseleave="this.style.transform='';this.style.boxShadow=''">
            <div class="balance-label" style="font-size:0.65rem; text-transform:uppercase; letter-spacing:0.5px; color:var(--text-secondary);">💸 ${isKo ? '총 출금 완료액' : 'Total Paid Out'}</div>
            <div class="balance-value" style="color:#ff9800; font-size:1.3rem; font-weight:800;">$${fmt(u.total_paid_out || 0)}</div>
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">▼ ${isKo ? '출금 신청 내역 보기' : 'Tap to view details'}</div>
        </div>`;

        dividendCardsHtml += '</div>';
        dividendCardsHtml += '<div id="today-detail-panel" style="display:none; margin-bottom:20px;"></div>';

        const promoEligible = cashWallet >= 3450;
        const promoBannerHtml = `
            <div class="card shining-promo ${promoEligible ? 'eligible' : 'learn'}" onclick="navigateTo('store')" style="cursor:pointer; margin-top:-4px; margin-bottom:16px;">
                <div style="display:flex; align-items:center; gap:12px;">
                    <div class="promo-icon" style="font-size:1.5rem;">${promoEligible ? '🔥' : '💡'}</div>
                    <div style="flex:1;">
                        <div style="font-weight:700; font-size:0.9rem; color:var(--text-primary); margin-bottom:2px; display:flex; align-items:center; gap:6px;">
                            <span>${promoEligible 
                                ? (isKo ? '월렛 재구매 혜택 가능!' : 'Wallet Repurchase Active!') 
                                : (isKo ? '월렛 재구매 프로모션 안내' : 'Wallet Repurchase Option')}</span>
                            ${promoEligible ? '<span class="pulse-dot"></span>' : ''}
                        </div>
                        <div style="font-size:0.75rem; color:var(--text-secondary); line-height:1.4;">
                            ${promoEligible 
                                ? (isKo ? '현재 월렛 잔액으로 수수료를 포함하여 $3,000 이상의 제품을 직접 구매하실 수 있습니다. 지금 쇼핑해보세요!' : 'You have enough balance to repurchase products of at least $3,000 directly using your wallet balance. Shop now!') 
                                : (isKo ? '월렛 잔액이 $3,450 이상 도달 시, 출금 대기 없이 직접 월렛 잔액으로 $3,000 이상의 제품을 구매하여 혜택을 극대화할 수 있습니다.' : 'When your wallet balance reaches $3,450 or more, you can repurchase products of $3,000+ directly from your wallet balance.')}
                        </div>
                    </div>
                </div>
            </div>
        `;

        let walletHtml = '<div class="view-title">' + t('navWallet') + '</div>' +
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
            promoBannerHtml +
            
            // Deposit Address Card
            '<div class="card" style="margin-top:20px; border:1px solid rgba(59,130,246,0.3); background:linear-gradient(135deg, rgba(59,130,246,0.05) 0%, rgba(0,0,0,0) 100%);">' +
                '<div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">' +
                    '<span style="font-size:1.15rem;">📥</span>' +
                    '<div class="section-title" style="margin:0;">' + (isKo ? 'TeloX 회사 입금 주소 (수동 승인/충전용)' : 'TeloX Company Deposit Address (Manual Funding)') + '</div>' +
                '</div>' +
                '<div style="display:flex; gap:10px; align-items:center; background:rgba(255,255,255,0.03); padding:10px 12px; border-radius:8px; border:1px solid var(--border-light);">' +
                    '<code style="font-family: monospace; font-size:0.82rem; color:var(--accent-gold); word-break:break-all; flex:1; user-select:all;">TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu</code>' +
                    '<button class="icon-btn" style="padding:6px 10px; font-size:0.75rem; display:flex; align-items:center; gap:4px; background:var(--bg-tertiary); border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="copyDepositAddress()">' +
                        '📋 <span id="copy-btn-text">' + (isKo ? '복사' : 'Copy') + '</span>' +
                    '</button>' +
                '</div>' +
                '<div style="font-size:0.68rem; color:var(--text-secondary); margin-top:8px;">' + (isKo ? '* 참고: 이 주소는 TeloX 본사 수동 입금 주소입니다. 송금 후 관리자에게 영수증을 제출해야 Cash Wallet에 반영됩니다.' : '* Note: This is the central company address. If you send USDT here, you must notify the Admin for manual Cash Wallet credit.') + '</div>' +
            '</div>' +

            (() => {
                const hasOnchain = state.user.usdt_deposit_address && (state.user.usdt_wallet_status === 'APPROVED' || state.user.usdt_wallet_status === 'approved');
                const labelTitle = hasOnchain ? t('payoutAvailable') : (isKo ? '현금 출금 가능액' : 'Cash Available');
                const labelDesc = hasOnchain 
                    ? (isKo ? '출금 가능액 (수수료 8% 공제 후: 관리비 5% + 센터비 3%)' : 'Available for payout after 8% fees (5% Admin + 3% Center)')
                    : (isKo ? '출금 가능액 (수수료 10% 공제 후: 관리 및 환전비 7% + 센터비 3%)' : 'Available for payout after 10% fees (7% Admin/Exchange + 3% Center)');
                return '<div class="card" style="margin-top:20px;">' +
                    '<div class="section-title">' + labelTitle + '</div>' +
                    '<div style="font-size:2rem; font-weight:800; color:var(--accent-gold); margin:10px 0;">$' + fmt(available) + '</div>' +
                    '<div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:15px;">' + labelDesc + '</div>' +
                    '<button class="btn-primary" style="width:100%; padding:15px;" ' + (available < 100 ? 'disabled' : '') + ' onclick="requestPayout(' + available + ')">' + t('requestPayout') + '</button>' +
                    (available < 100 ? '<div style="color:var(--accent-red); font-size:0.7rem; margin-top:8px; text-align:center;">* Minimum $100 required for payout</div>' : '') +
                '</div>';
            })() +
            '<div id="payout-requests-container" style="margin-bottom:20px;"></div>'
 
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
        renderUsdtWallet(c);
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
            <div style="text-align:center; margin-bottom:12px; color:var(--text-secondary); font-size:0.8rem; font-weight:600;">— ${isKo ? '또는' : 'OR'} —</div>
            <button class="btn-outline" style="width:100%; padding:15px; border-color:var(--accent-gold); color:var(--accent-gold);" onclick="requestWalletAllocation(${amount})">${isKo ? '2. TeloX 전용 온체인 지갑 발급 요청' : '2. Request TeloX System Wallet'}</button>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

window.requestWalletAllocation = async function(amount) {
    const isKo = state.currentLang === 'ko';
    try {
        await apiCall('/api/profile/request-wallet-address', 'POST');
        showToast(isKo ? '지갑 발급 요청이 성공적으로 접수되었습니다!' : 'Wallet address request submitted successfully!');
        if (state.user) {
            state.user.usdt_wallet_status = 'REQUESTED';
        }
        window.showWalletRequestPendingModal();
    } catch (e) {
        showToast(e.message);
    }
};

window.requestPayout = function(available) {
    const isKo = state.currentLang === 'ko';
    const cleanAvailable = Math.max(0, Math.floor(available * 100) / 100);
    
    const hasOnchainWallet = state.user.usdt_deposit_address && (state.user.usdt_wallet_status === 'APPROVED' || state.user.usdt_wallet_status === 'approved');
    
    if (hasOnchainWallet) {
        if (!state.user.usdt_wallet_address || !state.user.usdt_wallet_address.trim()) {
            if (state.user.usdt_wallet_status === 'REQUESTED') {
                window.showWalletRequestPendingModal();
            } else {
                window.showMissingWalletAddressModal(cleanAvailable);
            }
            return;
        }
    }

    const m = document.getElementById('modal-container');
    
    let noticeHtml = '';
    if (hasOnchainWallet) {
        noticeHtml = `
            <div style="background:rgba(59,130,246,0.08); border:1px solid rgba(59,130,246,0.3); border-radius:8px; padding:12px; font-size:0.75rem; text-align:left; line-height:1.5; margin-bottom:15px; color:var(--text-secondary);">
                ℹ️ ${isKo 
                    ? `귀하는 TeloX 온체인 지갑을 발급받으셨습니다. 출금 신청 시 등록된 외부 지갑 주소(<span style="color:var(--accent-gold); font-family:monospace;">${state.user.usdt_wallet_address}</span>)로 <strong>USDT(TRC-20)</strong>가 자동 송금됩니다. 총 수수료는 <strong>8%</strong>(관리비 5% + 센터비 3%)가 차감됩니다.` 
                    : `You have an issued TeloX on-chain wallet. Your payout will be sent automatically as <strong>USDT (TRC-20)</strong> to your registered address (<span style="color:var(--accent-gold); font-family:monospace;">${state.user.usdt_wallet_address}</span>). A total fee of <strong>8%</strong> (5% Admin + 3% Center) is deducted.`}
            </div>`;
    } else {
        noticeHtml = `
            <div style="background:rgba(255,183,77,0.08); border:1px solid rgba(255,183,77,0.3); border-radius:8px; padding:12px; font-size:0.75rem; text-align:left; line-height:1.5; margin-bottom:15px; color:var(--text-secondary);">
                ⚠️ ${isKo 
                    ? `귀하는 TeloX 온체인 지갑이 발급되지 않은 상태입니다. 출금 신청 시 <strong>실제 현금(USD $)</strong>으로 관리자가 수동 지급하며, <strong>총 10%의 수수료</strong>(기본 8% + 현금 환전 및 송금 수수료 2% 추가)가 차감됩니다.<br><br>💡 <strong>수수료를 8%로 낮추려면:</strong> 출금 취소 후 지갑 관리 메뉴에서 <strong>'TeloX 전용 온체인 지갑 발급 요청'</strong>을 진행하시기 바랍니다.` 
                    : `You do not have a TeloX issued on-chain wallet. Your payout will be processed as <strong>Real Cash (USD $)</strong> manually by the Admin. A total fee of <strong>10%</strong> (8% base + 2% cash exchange fee) is deducted.<br><br>💡 <strong>To reduce fees to 8%:</strong> Cancel this and click <strong>'Request TeloX System Wallet'</strong> in the wallet settings.`}
            </div>`;
    }

    m.innerHTML = `<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
        <div class="modal-content" style="max-width:420px;">
            <h2 style="color:var(--accent-gold);">${isKo ? '출금 신청' : 'Request Payout'}</h2>
            
            ${noticeHtml}
            
            <div style="margin:20px 0; text-align:center;">
                <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:5px;">${hasOnchainWallet ? (isKo ? 'USDT 출금 가능 금액' : 'USDT Available') : (isKo ? '현금 출금 가능 금액' : 'Cash Available')}</div>
                <div style="font-size:1.5rem; font-weight:800; color:var(--accent-gold);">$${fmt(cleanAvailable)}</div>
            </div>
            <div style="margin-bottom:20px;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px; text-align:left;">${isKo ? '신청 금액' : 'Request Amount'}</label>
                <input type="number" id="payout-amount" value="${cleanAvailable}" step="0.01" min="0.01" style="width:100%; font-size:1.2rem; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            </div>
            <button class="btn-primary" style="width:100%; padding:15px;" onclick="submitPayoutRequest()">${isKo ? '신청하기' : 'Submit Request'}</button>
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
    let amount = parseFloat(document.getElementById('payout-amount').value);
    if (isNaN(amount) || amount <= 0) return showToast(isKo ? '올바른 금액을 입력하세요.' : 'Please enter a valid amount');
    
    amount = Math.floor(amount * 100) / 100;
    
    if (amount < 100) {
        return showToast(isKo ? '최소 출금 요청 금액은 $100입니다.' : 'Minimum payout request is $100');
    }
    
    if (!state.user.usdt_wallet_address || !state.user.usdt_wallet_address.trim()) {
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
    const text = "TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu";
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
