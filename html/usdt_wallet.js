window.renderUsdtWallet = async function(container) {
    if (!state.user) return;
    const isKo = state.currentLang === 'ko';
    try {
        const info = await api.getUsdtInfo();
        if (!info) return;
        
        const feeInfo = await apiCall('/api/wallet/usdt-withdraw-fee').catch(() => ({ 
            fee_usdt: 5.00, min_withdrawal: 100, internal_fee_pct: 8,
            internal_telox_pct: 5, internal_center_pct: 3
        }));
        window._usdtFlatFee = feeInfo.fee_usdt || 5.00;
        window._usdtMinWithdraw = feeInfo.min_withdrawal || 100;
        window._usdtInternalFeePct = feeInfo.internal_fee_pct || 8;
        window._usdtGasFeeTrc20 = feeInfo.gas_fee_trc20 || 7.00;
        window._usdtGasFeeBep20 = feeInfo.gas_fee_bep20 || 1.50;
        window._usdtTwoStep = feeInfo.two_step_routing !== false;

        const hasTrc20 = info.wallet_status === 'APPROVED' && info.deposit_address;
        const hasBep20 = info.bep20_wallet_status === 'APPROVED' && info.bep20_deposit_address;
        const trcRequested = info.wallet_status === 'REQUESTED';
        const bepRequested = info.bep20_wallet_status === 'REQUESTED';
        const hasAnyWallet = hasTrc20 || hasBep20;
        const hasPending = trcRequested || bepRequested;
        const balance = info.balance || 0;
        const displayBal = (info.total_balance !== undefined && info.total_balance !== null) ? info.total_balance : balance;
        const txs = info.transactions || [];
        const tc = '#c78b4a', bc = '#F0B90B';
        const tbg = 'rgba(199,139,74,0.12)', bbg = 'rgba(240,185,11,0.12)';
        const tbrd = 'rgba(199,139,74,0.35)', bbrd = 'rgba(240,185,11,0.35)';

        let html = '';

        // === No wallet and no pending: network picker + external wallet option ===
        if (!hasAnyWallet && !hasPending) {
            html += '<div class="card" style="margin-top:20px; border:1px solid rgba(255,183,77,0.3); background:linear-gradient(135deg, rgba(255,183,77,0.05) 0%, rgba(0,0,0,0) 100%);">' +
                '<div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">' +
                    '<span style="font-size:1.15rem;">🔒</span>' +
                    '<div class="section-title" style="margin:0; flex:1;">' + (isKo ? 'TeloX USDT 지갑 발급' : 'Issue TeloX USDT Wallet') + '</div>' +
                '</div>' +
                '<p style="color:var(--text-secondary); font-size:0.85rem; margin-bottom:15px; line-height:1.5;">' +
                    (isKo
                        ? '온체인 USDT 거래를 위해 TeloX 개인 지갑을 생성할 수 있습니다.<br><br><strong>발급 조건:</strong> Current Wallet 잔액 $100 이상이면 즉시 자동 발급. 잔액이 부족하면 외부 지갑에서 회사 지갑으로 $110를 보내 관리자 확인 후 발급 ($100 충전 + $10 수수료).'
                        : 'Generate a personal TeloX USDT wallet for on-chain deposits and payouts.<br><br><strong>Requirement:</strong> $100+ Current Wallet balance for instant auto-issuance. If below $100, send $110 USDT to the corporate wallet for admin-assisted issuance ($100 credit + $10 setup fee).') +
                '</p>' +
                '<div style="margin-bottom:16px; padding:10px 14px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary);">' +
                    '<div style="font-weight:700; color:var(--text-primary); margin-bottom:8px; font-size:0.8rem;">🌐 ' + (isKo ? 'TeloX 지갑 발급 — 네트워크 선택' : 'Issue TeloX Wallet — Choose Network') + '</div>' +
                    '<div onclick="requestWalletFromDashboard(\'TRC-20\')" style="cursor:pointer; padding:10px; border-radius:6px; margin-bottom:6px; border:1px solid ' + tbrd + '; background:rgba(199,139,74,0.04);">' +
                        '<div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">' +
                            '<span style="font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + tbg + '; color:' + tc + '; border:1px solid ' + tbrd + ';">TRC-20</span>' +
                            '<span style="font-weight:700; font-size:0.85rem; color:white;">' + (isKo ? '트론 네트워크' : 'Tron Network') + '</span>' +
                        '</div>' +
                        '<div style="font-size:0.72rem; color:var(--text-secondary);">' + (isKo ? '주소 T로 시작 · 가장 널리 사용 · 대부분의 거래소 지원' : 'Address starts with T · Most widely used · Exchange support') + '</div>' +
                    '</div>' +
                    '<div onclick="requestWalletFromDashboard(\'BEP-20\')" style="cursor:pointer; padding:10px; border-radius:6px; border:1px solid ' + bbrd + '; background:rgba(240,185,11,0.04);">' +
                        '<div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">' +
                            '<span style="font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + bbg + '; color:' + bc + '; border:1px solid ' + bbrd + ';">BEP-20</span>' +
                            '<span style="font-weight:700; font-size:0.85rem; color:white;">' + (isKo ? 'BNB 스마트 체인' : 'BNB Smart Chain') + '</span>' +
                        '</div>' +
                        '<div style="font-size:0.72rem; color:var(--text-secondary);">' + (isKo ? '주소 0x로 시작 · BNB 생태계 · 저렴한 수수료' : 'Address starts with 0x · BNB ecosystem · Low fees') + '</div>' +
                    '</div>' +
                '</div>' +
                '<div style="padding:10px 14px; border-radius:8px; border:1px solid var(--border-light); background:rgba(255,255,255,0.02);">' +
                    '<div style="font-weight:700; color:var(--text-primary); margin-bottom:8px; font-size:0.8rem;">🔗 ' + (isKo ? '또는, 이미 보유한 외부 지갑 주소 등록' : 'Or, register your existing external wallet') + '</div>' +
                    '<p style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:10px; line-height:1.5;">' +
                        (isKo
                            ? '이미 개인 지갑(Trust Wallet, MetaMask, 거래소 등)을 보유하고 계신가요? 기존 지갑 주소를 등록하면 출금 시 해당 지갑으로 USDT가 전송됩니다. 네트워크에 맞는 형식으로 입력하세요.'
                            : 'Already have a wallet (Trust Wallet, MetaMask, exchange, etc.)? Register your existing address and payouts will be sent there. Enter the address in the correct network format.') +
                    '</p>' +
                    '<div style="display:flex; gap:8px;">' +
                        '<input type="text" id="register-external-address" placeholder="' + (isKo ? 'T... (TRC-20) 또는 0x... (BEP-20)' : 'T... (TRC-20) or 0x... (BEP-20)') + '" style="flex:1; padding:10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.82rem;">' +
                        '<button class="btn-primary" style="padding:10px 16px; font-size:0.82rem; font-weight:700; border-radius:6px; white-space:nowrap;" onclick="_registerExternalWallet()">' + (isKo ? '등록' : 'Register') + '</button>' +
                    '</div>' +
                '</div>' +
            '</div>';
            _insert(container, html);
            return;
        }

        // === Pending wallets ===
        if (!hasAnyWallet && hasPending) {
            const pn = trcRequested ? 'TRC-20' : 'BEP-20';
            const prc = pn === 'BEP-20' ? bc : tc;
            const pbg = pn === 'BEP-20' ? bbg : tbg;
            const pbd = pn === 'BEP-20' ? bbrd : tbrd;
            html += '<div class="card" style="margin-top:20px; border:1px solid rgba(255,183,77,0.4); background:linear-gradient(135deg, rgba(255,183,77,0.07) 0%, rgba(0,0,0,0) 100%);">' +
                '<div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">' +
                    '<span style="font-size:1.15rem;">⏳</span>' +
                    '<div class="section-title" style="margin:0; flex:1;">' + (isKo ? '지갑 발급 대기 중' : 'Wallet Issuance Pending') + '</div>' +
                    '<span style="font-size:0.68rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + pbg + '; color:' + prc + '; border:1px solid ' + pbd + ';">' + pn + '</span>' +
                '</div>' +
                '<p style="color:var(--text-secondary); font-size:0.85rem; margin-bottom:15px; line-height:1.5;">' +
                    (isKo
                        ? '발급 신청이 접수되었습니다. 외부 지갑에서 회사 지갑으로 <strong>$110.00 USDT(' + pn + ')</strong>를 보내면 관리자가 입금 확인 후 지갑을 발급합니다.'
                        : 'Your request has been submitted. Send <strong>$110.00 USDT (' + pn + ')</strong> to the corporate wallet; admin will verify and issue your wallet.') +
                '</p>' +
                '<button class="btn-primary" style="width:100%; padding:12px; background:var(--accent-gold); border:none; color:black; font-weight:700; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard(\'' + pn + '\')">' +
                  '💳 ' + (isKo ? '입금 안내 다시 보기' : 'View Deposit Instructions') +
                '</button>' +
            '</div>';
            _insert(container, html);
            return;
        }

        // === Active wallet(s) ===
        const lbl = isKo ? 'USDT 개인 지갑' : (hasTrc20 && hasBep20 ? 'My USDT Wallets' : 'My USDT Wallet');
        html += '<div class="card" style="margin-top:16px; border:1px solid rgba(212,175,55,0.3); background:linear-gradient(135deg,rgba(212,175,55,0.06) 0%,rgba(0,0,0,0) 100%);">' +
            '<div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">' +
                '<span style="font-size:1.15rem;">💰</span>' +
                '<div class="section-title" style="margin:0;">' + lbl + '</div>' +
            '</div>' +
            '<div style="font-size:2rem; font-weight:800; color:var(--accent-green); margin:8px 0 12px 0;">' + Number(displayBal).toFixed(2) + ' USDT</div>';

        const trcTxs = txs.filter(tx => _txNetwork(tx) === 'TRC-20');
        const bepTxs = txs.filter(tx => _txNetwork(tx) === 'BEP-20');
        if (hasTrc20) html += _walletCard('TRC-20', info.deposit_address, 'https://tronscan.org/#/address/' + info.deposit_address, tc, tbg, tbrd, isKo, trcTxs, info.trc20_balance);
        if (hasBep20) html += _walletCard('BEP-20', info.bep20_deposit_address, 'https://bscscan.com/address/' + info.bep20_deposit_address, bc, bbg, bbrd, isKo, bepTxs, info.bep20_balance);
        html += '</div>';

        // === Offer to issue the missing wallet network (BEP-20 is cheaper & faster) ===
        if (hasTrc20 && !hasBep20) {
            if (bepRequested) {
                html += '<div class="card" style="margin-top:12px; border:1px solid ' + bbrd + '; background:linear-gradient(135deg, rgba(240,185,11,0.06) 0%, rgba(0,0,0,0) 100%);">' +
                    '<div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">' +
                        '<span style="font-size:1.05rem;">⏳</span>' +
                        '<div class="section-title" style="margin:0;">' + (isKo ? 'BEP-20 지갑 발급 대기 중' : 'BEP-20 Wallet Pending') + '</div>' +
                    '</div>' +
                    '<p style="font-size:0.8rem; color:var(--text-secondary); line-height:1.5;">' +
                        (isKo
                            ? 'BEP-20 지갑 발급 신청이 접수되었습니다. 외부 지갑에서 회사 지갑으로 <strong>$110.00 USDT (BEP-20)</strong>을 보내면 관리자가 발급해 드립니다.'
                            : 'Your BEP-20 wallet request is pending. Once your <strong>$110.00 USDT (BEP-20)</strong> reaches the corporate wallet, admin will issue your BEP-20 wallet.') +
                    '</p>' +
                    '<button class="btn-primary" style="width:100%; padding:11px; background:var(--accent-gold); border:none; color:black; font-weight:700; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard(\'BEP-20\')">' +
                        '💳 ' + (isKo ? '입금 안내 다시 보기' : 'View Deposit Instructions') +
                    '</button>' +
                '</div>';
            } else {
                html += '<div class="card" style="margin-top:12px; border:1px solid ' + bbrd + '; background:linear-gradient(135deg, rgba(240,185,11,0.07) 0%, rgba(0,0,0,0) 100%);">' +
                    '<div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">' +
                        '<span style="font-size:1.05rem;">⚡</span>' +
                        '<div class="section-title" style="margin:0; flex:1;">' + (isKo ? 'BEP-20 지갑도 받아보세요' : 'Also Add a BEP-20 Wallet') + '</div>' +
                        '<span style="font-size:0.66rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + bbg + '; color:' + bc + '; border:1px solid ' + bbrd + ';">BEP-20</span>' +
                    '</div>' +
                    '<p style="font-size:0.78rem; color:var(--text-secondary); line-height:1.5; margin-bottom:10px;">' +
                        (isKo
                            ? 'BEP-20은 <strong>더 저렴하고 더 빠릅니다</strong>. TRC-20과 함께 BNB 생태계 지갑(0x...)도 추가로 받고 싶으시면 아래 버튼을 눌러 발급 신청하세요.<br><br><strong>BNB 가스 설정:</strong> 발급 시 현금 지갑에서 <strong>$50.00</strong> 차감 (처리 수수료 $5 포함) → <strong>$45 상당의 BNB</strong>가 새 지갑에 충전되어 BEP-20 거래가 가능합니다.'
                            : 'BEP-20 (BNB Smart Chain) is <strong>cheaper and faster</strong>. Add a BEP-20 wallet (0x...) alongside your TRC-20 wallet with one tap.<br><br><strong>BNB Gas Setup:</strong> a <strong>$50.00</strong> charge is deducted from your Cash Wallet on issuance ($5 processing fee) and <strong>$45 of BNB</strong> is funded into your new wallet so you can pay BSC network fees to transact USDT.') +
                    '</p>' +
                    '<div style="display:flex; gap:8px; margin-bottom:10px;">' +
                        '<div style="flex:1; background:rgba(240,185,11,0.08); border:1px solid rgba(240,185,11,0.25); border-radius:8px; padding:8px 10px; text-align:center;">' +
                            '<div style="font-size:0.66rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">' + (isKo ? '현금 지갑 차감' : 'Cash Deducted') + '</div>' +
                            '<div style="font-weight:800; color:' + bc + '; font-size:0.95rem;">$50.00</div>' +
                        '</div>' +
                        '<div style="flex:1; background:rgba(240,185,11,0.08); border:1px solid rgba(240,185,11,0.25); border-radius:8px; padding:8px 10px; text-align:center;">' +
                            '<div style="font-size:0.66rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">' + (isKo ? '지갑에 충전' : 'BNB Funded') + '</div>' +
                            '<div style="font-weight:800; color:' + bc + '; font-size:0.95rem;">≈$45</div>' +
                        '</div>' +
                    '</div>' +
                    '<button class="btn-primary" style="width:100%; padding:12px; background:' + bc + '; border:none; color:#000; font-weight:800; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard(\'BEP-20\')">' +
                        (isKo ? 'BEP-20 지갑 발급 신청' : 'Get My BEP-20 Wallet') +
                    '</button>' +
                '</div>';
            }
        } else if (hasBep20 && !hasTrc20) {
            if (trcRequested) {
                html += '<div class="card" style="margin-top:12px; border:1px solid ' + tbrd + '; background:linear-gradient(135deg, rgba(199,139,74,0.06) 0%, rgba(0,0,0,0) 100%);">' +
                    '<div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">' +
                        '<span style="font-size:1.05rem;">⏳</span>' +
                        '<div class="section-title" style="margin:0;">' + (isKo ? 'TRC-20 지갑 발급 대기 중' : 'TRC-20 Wallet Pending') + '</div>' +
                    '</div>' +
                    '<p style="font-size:0.8rem; color:var(--text-secondary); line-height:1.5;">' +
                        (isKo
                            ? 'TRC-20 지갑 발급 신청이 접수되었습니다. 외부 지갑에서 회사 지갑으로 <strong>$110.00 USDT (TRC-20)</strong>을 보내면 관리자가 발급해 드립니다.'
                            : 'Your TRC-20 wallet request is pending. Once your <strong>$110.00 USDT (TRC-20)</strong> reaches the corporate wallet, admin will issue your TRC-20 wallet.') +
                    '</p>' +
                    '<button class="btn-primary" style="width:100%; padding:11px; background:var(--accent-gold); border:none; color:black; font-weight:700; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard(\'TRC-20\')">' +
                        '💳 ' + (isKo ? '입금 안내 다시 보기' : 'View Deposit Instructions') +
                    '</button>' +
                '</div>';
            } else {
                html += '<div class="card" style="margin-top:12px; border:1px solid ' + tbrd + '; background:linear-gradient(135deg, rgba(199,139,74,0.07) 0%, rgba(0,0,0,0) 100%);">' +
                    '<div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">' +
                        '<span style="font-size:1.05rem;">⚡</span>' +
                        '<div class="section-title" style="margin:0; flex:1;">' + (isKo ? 'TRC-20 지갑도 받아보세요' : 'Also Add a TRC-20 Wallet') + '</div>' +
                        '<span style="font-size:0.66rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + tbg + '; color:' + tc + '; border:1px solid ' + tbrd + ';">TRC-20</span>' +
                    '</div>' +
                    '<p style="font-size:0.78rem; color:var(--text-secondary); line-height:1.5; margin-bottom:10px;">' +
                        (isKo
                            ? 'TRC-20 지갑도 추가로 받고 싶으시면 아래 버튼을 눌러 발급 신청하세요.'
                            : 'Also want a TRC-20 wallet (T...) alongside your BEP-20 one? Request it here.') +
                    '</p>' +
                    '<button class="btn-primary" style="width:100%; padding:12px; background:' + tc + '; border:none; color:#fff; font-weight:800; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard(\'TRC-20\')">' +
                        (isKo ? 'TRC-20 지갑 발급 신청' : 'Get My TRC-20 Wallet') +
                    '</button>' +
                '</div>';
            }
        }

        // === Wallet-to-Wallet Move section (External move out / On-chain P2P) ===
        const moveNetworks = [];
        if (hasTrc20) moveNetworks.push('TRC-20');
        if (hasBep20) moveNetworks.push('BEP-20');
        window._uwNetworks = moveNetworks;
        html += '<div class="card" style="margin-top:12px;">' +
            '<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px;">' +
                '<div class="section-title" style="margin:0;">' + (isKo ? 'USDT 지갑 이동' : 'USDT Wallet Move') + '</div>' +
                '<div style="display:flex;">' +
                    '<button id="uw-move-ext-btn" class="btn-outline" style="padding:5px 12px; font-size:0.72rem; font-weight:700;" onclick="uwSetMoveTab(\'ext\')">' + (isKo ? '외부 이동' : 'External Move') + '</button>' +
                    '<button id="uw-move-p2p-btn" class="btn-outline" style="padding:5px 12px; font-size:0.72rem; font-weight:700; margin-left:6px;" onclick="uwSetMoveTab(\'p2p\')">' + (isKo ? '온체인 P2P' : 'On-chain P2P') + '</button>' +
                '</div>' +
            '</div>' +
            '<div id="uw-move-body"></div>' +
            '<div style="font-size:0.68rem; color:var(--text-secondary); margin-top:10px; line-height:1.5;">' +
                '⚡ ' + (isKo ? '이동/송금은 동일 네트워크 내에서만 가능합니다: ' : 'Moves always stay on the same network: ') +
                moveNetworks.map(n => (n === 'BEP-20' ? '<span style="color:#F0B90B;">BEP-20</span>' : '<span style="color:#c78b4a;">TRC-20</span>')).join(' / ') +
            '</div>' +
        '</div>';

        // Payout section
        const available = (parseFloat(state.user.cash_wallet || 0) * 0.92).toFixed(2);
        html += '<div class="card" style="margin-top:12px;">' +
            '<div class="section-title">' + (isKo ? 'Cash → USDT 출금 가능액' : 'Cash → USDT Available') + '</div>' +
            '<div style="font-size:1.8rem; font-weight:800; color:var(--accent-gold); margin:10px 0;">$' + fmt(available) + '</div>' +
            '<div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:15px;">' + (isKo ? '8% 수수료 공제 후 (관리비 5% + 센터비 3%). ' + (hasBep20 ? 'BEP-20' : '') + (hasTrc20 ? 'TRC-20' : '') + ' 지갑으로 출금됩니다.' : 'After 8% fee (5% Admin + 3% Center). Pays out to your ' + (hasBep20 ? 'BEP-20' : '') + (hasTrc20 ? 'TRC-20' : '') + ' wallet.') + '</div>' +
            '<button class="btn-primary" style="width:100%; padding:15px;" ' + (available < 100 ? 'disabled' : '') + ' onclick="requestPayout(' + available + ')">' + (isKo ? 'USDT 출금 신청' : 'Request USDT Payout') + '</button>' +
            (available < 100 ? '<div style="color:var(--accent-red); font-size:0.7rem; margin-top:8px; text-align:center;">* ' + (isKo ? '최소 $100 부터 출금 가능' : 'Minimum $100 for payout') + '</div>' : '') +
        '</div>';

        _insert(container, html);

        // Initialize the wallet-to-wallet move section (when wallets are active)
        if (typeof uwSetMoveTab === 'function' && document.getElementById('uw-move-body')) {
            uwSetMoveTab('ext');
        }
    } catch (e) {
        console.error('USDT wallet render error:', e);
    }
};

function _txNetwork(tx) {
    const probe = ((tx.description || '') + ' ' + (tx.to_address || '') + ' ' + (tx.from_address || '')).toLowerCase();
    if (probe.indexOf('bep-20') !== -1 || probe.indexOf('bep20') !== -1 || probe.indexOf('bsc') !== -1 || /0x[a-f0-9]{40}/.test(probe)) return 'BEP-20';
    return 'TRC-20';
}

function _walletCard(net, addr, explorer, color, bg, border, isKo, txs, bal) {
    txs = txs || [];
    const rows = txs.length
        ? txs.map(tx => {
            const isIn = tx.tx_type === 'deposit' || tx.tx_type === 'internal_receive' || tx.tx_type === 'wallet_issuance_fee';
            const c = isIn ? 'var(--accent-green)' : 'var(--accent-red)';
            const sign = isIn ? '+' : '-';
            let label = tx.tx_type;
            if (tx.tx_type === 'deposit') label = isKo ? '입금' : 'Deposit';
            else if (tx.tx_type === 'withdrawal') label = isKo ? '출금' : 'Withdraw';
            else if (tx.tx_type === 'payout') label = isKo ? '정산' : 'Payout';
            else if (tx.tx_type === 'internal_payout') label = isKo ? '내부송금' : 'Internal Send';
            else if (tx.tx_type === 'internal_receive') label = isKo ? '내부수신' : 'Internal Receive';
            const explorerUrl = net === 'BEP-20' ? 'https://bscscan.com/tx/' : 'https://tronscan.org/#/transaction/';
            const showHash = tx.tx_hash && ['manual', 'pending_trx', 'manual_override'].indexOf(tx.tx_hash) === -1;
            const statusBadge = tx.status === 'failed'
                ? '<span style="color:var(--accent-red); font-weight:700; font-size:0.65rem;"> ' + (isKo ? '실패' : 'Failed') + '</span>'
                : (tx.status === 'pending' ? '<span style="color:var(--accent-gold); font-size:0.65rem;"> ' + (isKo ? '대기' : 'Pending') + '</span>' : '');
            return '<div style="display:flex; justify-content:space-between; align-items:center; padding:8px 0; border-bottom:1px solid var(--border-light); font-size:0.76rem;">' +
                '<div style="min-width:0; padding-right:10px;">' +
                    '<div style="font-weight:600;">' + label + statusBadge + '</div>' +
                    '<div style="color:var(--text-secondary); font-size:0.68rem;">' + (tx.created_at ? new Date(tx.created_at).toLocaleString() : '') + '</div>' +
                    '<div style="color:var(--text-secondary); font-size:0.66rem; word-break:break-all;">' + (tx.description || '') + '</div>' +
                    (showHash ? '<a href="' + explorerUrl + tx.tx_hash + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-size:0.62rem; text-decoration:none;">🔗 ' + tx.tx_hash.slice(0, 18) + '…</a>' : '') +
                '</div>' +
                '<div style="text-align:right; flex-shrink:0;">' +
                    '<div style="color:' + c + '; font-weight:700;">' + sign + Number(tx.amount).toFixed(2) + ' USDT</div>' +
                    (Number(tx.fee) > 0 ? '<div style="font-size:0.64rem; color:var(--text-secondary);">' + (isKo ? '수수료' : 'Fee') + ': ' + Number(tx.fee).toFixed(2) + '</div>' : '') +
                '</div>' +
            '</div>';
        }).join('')
        : '<div style="padding:14px 0; color:var(--text-secondary); font-size:0.75rem; text-align:center;">' + (isKo ? '아직 ' + net + ' 거래 내역이 없습니다.' : 'No ' + net + ' transactions yet.') + '</div>';
    return '<div style="margin-top:10px; padding:12px; border-radius:8px; border:1px solid ' + border + '; background:' + bg + ';">' +
        '<div style="display:flex; align-items:center; gap:6px; margin-bottom:8px;">' +
            '<span style="font-size:0.7rem; font-weight:700; padding:2px 8px; border-radius:10px; background:' + bg + '; color:' + color + '; border:1px solid ' + border + ';">' + net + '</span>' +
            '<span style="font-size:0.75rem; color:var(--text-secondary);">' + (isKo ? '개인 입금 주소' : 'Personal Deposit') + '</span>' +
        '</div>' +
        '<div style="display:flex; gap:8px; align-items:center;">' +
            '<code style="font-family:monospace; font-size:0.78rem; color:var(--accent-gold); word-break:break-all; flex:1; cursor:pointer; user-select:all;" onclick="_toggleWalletTxs(\'' + net + '\')" title="' + (isKo ? '클릭하여 거래 내역 보기' : 'Click to view transactions') + '">' + addr + '</code>' +
            '<button class="icon-btn" style="padding:4px 8px; font-size:0.7rem; border:1px solid var(--border-light); border-radius:5px; cursor:pointer;" onclick="copyText(\'' + addr + '\')">📋</button>' +
        '</div>' +
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-top:8px; padding-top:8px; border-top:1px solid var(--border-light);">' +
            '<span style="font-size:0.7rem; color:var(--text-secondary);">' + net + ' ' + (isKo ? 'USDT 잔액' : 'USDT Balance') + '</span>' +
            '<span style="font-weight:800; color:var(--accent-green); font-size:0.95rem;">' + Number(bal !== undefined && bal !== null ? bal : 0).toFixed(2) + ' USDT</span>' +
        '</div>' +
        '<div style="margin-top:8px;">' +
            '<a href="' + explorer + '" target="_blank" rel="noopener" style="font-size:0.7rem; color:var(--accent-blue); text-decoration:none;">🔍 ' + (net === 'BEP-20' ? 'BscScan' : 'TronScan') + '</a>' +
            '<button class="btn-outline" style="margin-left:10px; padding:4px 10px; font-size:0.68rem; border:1px solid ' + border + '; color:' + color + '; background:transparent; border-radius:5px; cursor:pointer;" onclick="_toggleWalletTxs(\'' + net + '\')">' +
                (isKo ? (txs.length ? '거래 내역 보기 (' + txs.length + ')' : '거래 내역') : (txs.length ? 'View Transactions (' + txs.length + ')' : 'Transactions')) + '</button>' +
        '</div>' +
        '<div id="uw-txs-' + net + '" style="display:none; margin-top:10px; border-top:1px solid var(--border-light); padding-top:4px;">' + rows + '</div>' +
    '</div>';
}

window._toggleWalletTxs = function(net) {
    var el = document.getElementById('uw-txs-' + net);
    if (el) el.style.display = el.style.display === 'none' ? 'block' : 'none';
};

window.uwSetMoveTab = function(tab) {
    const isKo = state.currentLang === 'ko';
    const body = document.getElementById('uw-move-body');
    const extBtn = document.getElementById('uw-move-ext-btn');
    const p2pBtn = document.getElementById('uw-move-p2p-btn');
    if (!body) return;
    if (extBtn) extBtn.style.background = tab === 'ext' ? 'var(--accent-gold)' : 'var(--bg-tertiary)';
    if (extBtn) extBtn.style.color = tab === 'ext' ? '#000' : 'white';
    if (p2pBtn) p2pBtn.style.background = tab === 'p2p' ? 'var(--accent-gold)' : 'var(--bg-tertiary)';
    if (p2pBtn) p2pBtn.style.color = tab === 'p2p' ? '#000' : 'white';

    if (tab === 'ext') {
        const f = window._usdtFlatFee !== undefined ? window._usdtFlatFee : 5.00;
        const gfTrc = window._usdtGasFeeTrc20 !== undefined ? window._usdtGasFeeTrc20 : 7.00;
        const gfBep = window._usdtGasFeeBep20 !== undefined ? window._usdtGasFeeBep20 : 1.50;
        const min = window._usdtMinWithdraw !== undefined ? window._usdtMinWithdraw : 100;
        body.innerHTML = '<div style="font-size:0.78rem; color:var(--text-secondary); margin-bottom:10px;">' +
            (isKo ? '개인 지갑/거래소로 외부 출금합니다. 정액 수수료: 첫 회 $' + f + ', 이후 $3. 가스 수수료: TRC-20 $' + gfTrc + ' / BEP-20 $' + gfBep + '. 최소 $' + min + '. 외부 송금은 회사 지갑 → 내 지갑 → 외부 지갑 순으로 진행됩니다. 주소 시작문자를 확인한 후 재확인 절차를 거쳐 실행됩니다.' : 'Send USDT to your external wallet/exchange. Flat fee: $' + f + ' first time, $3 after. Gas fee: $' + gfTrc + ' (TRC-20) / $' + gfBep + ' (BEP-20). Min $' + min + '. External transfers route corporate wallet → your wallet → external wallet. We verify the address prefix, then require hard confirmation before sending.') +
        '</div>' +
        '<div style="display:flex; flex-direction:column; gap:8px;">' +
            '<input type="number" id="uw-ext-amount" placeholder="' + (isKo ? '금액 (USDT)' : 'Amount (USDT)') + '" min="' + min + '" step="0.01" style="width:100%; padding:10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">' +
            '<input type="text" id="uw-ext-address" placeholder="' + (isKo ? '받는 주소 (T... TRC-20 / 0x... BEP-20)' : 'Recipient (T... TRC-20 / 0x... BEP-20)') + '" oninput="uwDetectExtNetwork()" style="width:100%; padding:10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">' +
            '<div id="uw-ext-net-hint" style="font-size:0.72rem; color:var(--text-secondary); min-height:16px;"></div>' +
            '<button class="btn-primary" style="width:100%; padding:12px;" onclick="uwConfirmExternalMove()">' + (isKo ? '재확인 후 외부 이동' : 'Confirm & Move Out') + '</button>' +
        '</div>';
        uwDetectExtNetwork();
    } else {
        body.innerHTML = '<div style="font-size:0.78rem; color:var(--text-secondary); margin-bottom:10px;">' +
            (isKo ? '다른 TeloX 회원에게 온체인 전송. 수수료 8%(TeloX 5% + 센터 3%). 수신자도 <strong>동일 네트워크</strong> 지갑이 필요합니다. 실행 전 재확인 절차가 진행됩니다.' : 'Send to another TeloX member on-chain. Fee 8% (TeloX 5% + Center 3%). Recipient must have a <strong>same-network</strong> wallet. A confirm step runs before sending.') +
        '</div>' +
        '<div style="display:flex; flex-direction:column; gap:8px;">' +
            '<input type="text" id="uw-p2p-recipient" placeholder="' + (isKo ? '수신자 (이메일 / TeloX ID / 지갑 주소)' : 'Recipient (email / TeloX ID / wallet address)') + '" style="width:100%; padding:10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">' +
            '<input type="number" id="uw-p2p-amount" placeholder="' + (isKo ? '금액 (USDT)' : 'Amount (USDT)') + '" min="100" step="0.01" style="width:100%; padding:10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">' +
            '<button class="btn-primary" style="width:100%; padding:12px;" onclick="uwConfirmP2P()">' + (isKo ? '재확인 후 전송' : 'Confirm & Send') + '</button>' +
        '</div>';
    }
};

window.uwDetectExtNetwork = function() {
    const isKo = state.currentLang === 'ko';
    const hint = document.getElementById('uw-ext-net-hint');
    if (!hint) return;
    const address = (document.getElementById('uw-ext-address')?.value || '').trim();
    if (!address) { hint.innerHTML = ''; return; }
    const nets = window._uwNetworks || [];
    let det = null;
    if (address.startsWith('0x')) det = 'BEP-20';
    else if (address.startsWith('T')) det = 'TRC-20';
    if (!det) {
        hint.innerHTML = '<span style="color:var(--accent-red);">⚠ ' + (isKo ? '주소는 T(TRC-20) 또는 0x(BEP-20)로 시작해야 합니다.' : 'Address must start with T (TRC-20) or 0x (BEP-20).') + '</span>';
        return;
    }
    if (!nets.includes(det) && nets.length > 0) {
        hint.innerHTML = '<span style="color:var(--accent-red);">⚠ ' + (isKo ? '보유 지갑 네트워크와 다릅니다 (' + det + ').' : 'This is ' + det + ', but you only hold: ' + nets.join(', ') + '.') + '</span>';
        return;
    }
    hint.innerHTML = '<span style="color:var(--accent-green);">✔ ' + (isKo ? '감지된 네트워크: ' : 'Detected network: ') +
        (det === 'BEP-20' ? '<span style="color:#F0B90B;">BEP-20</span>' : '<span style="color:#c78b4a;">TRC-20</span>') + '</span>';
};

window.uwConfirmExternalMove = async function() {
    const isKo = state.currentLang === 'ko';
    const amount = parseFloat(document.getElementById('uw-ext-amount')?.value);
    const address = (document.getElementById('uw-ext-address')?.value || '').trim();
    const nets = window._uwNetworks || [];
    if (!amount || amount <= 0) { showToast(isKo ? '금액을 입력하세요.' : 'Enter a valid amount.'); return; }
    const isTrc20 = address.length === 34 && address[0] === 'T';
    const isBep20 = address.startsWith('0x') && address.length === 42;
    const net = isBep20 ? 'BEP-20' : (isTrc20 ? 'TRC-20' : null);
    if (!net) { showToast(isKo ? '올바른 TRC-20(T...) 또는 BEP-20(0x...) 주소를 입력하세요.' : 'Enter a valid TRC-20 (T...) or BEP-20 (0x...) address.'); return; }
    if (nets.length && !nets.includes(net)) {
        showToast((isKo ? '보유 지갑 네트워크(' : 'You only hold ') + nets.join(', ') + (isKo ? ')와 다른 네트워크 주소입니다.' : '. This address is on a network you do not hold.'));
        return;
    }

    const f = window._usdtFlatFee !== undefined ? window._usdtFlatFee : 5.00;
    const gf = net === 'BEP-20'
        ? (window._usdtGasFeeBep20 !== undefined ? window._usdtGasFeeBep20 : 1.50)
        : (window._usdtGasFeeTrc20 !== undefined ? window._usdtGasFeeTrc20 : 7.00);
    const shortAddr = address.slice(0, 6) + '…' + address.slice(-6);
    const mEl = document.getElementById('modal-container');
    mEl.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:440px;">
                <h2 style="color:var(--accent-red); display:flex; align-items:center; gap:8px;">⚠️ ${isKo ? '외부 이동 재확인' : 'Confirm External Move'}</h2>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.5; margin:12px 0;">
                    ${isKo ? '아래 내용을 주의 깊게 확인해 주세요. 블록체인 거래는 되돌릴 수 없습니다.' : 'Please review carefully. Blockchain transactions are irreversible.'}
                </p>
                <div style="background:var(--bg-tertiary); border-radius:8px; padding:14px; margin-bottom:16px;">
                    <table style="width:100%; border-collapse:collapse; font-size:0.8rem;">
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '금액' : 'Amount'}</td><td style="text-align:right; font-weight:800; color:var(--accent-gold);">$${fmt(amount, 2)} USDT</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '네트워크' : 'Network'}</td><td style="text-align:right; font-weight:700;">${net}</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '수수료' : 'Fee'}</td><td style="text-align:right; font-weight:700;">$${(f + gf).toFixed(2)} (${isKo ? '정액 $' + f + ' + 가스 $' + gf : 'flat $' + f + ' + gas $' + gf})</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '경로' : 'Route'}</td><td style="text-align:right; font-weight:700; font-size:0.72rem;">${isKo ? '회사 지갑 → 내 지갑 → 외부' : 'corporate → your wallet → external'}</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '받는 주소' : 'To Address'}</td><td style="text-align:right; font-family:monospace; font-size:0.72rem; word-break:break-all; max-width:180px;">${shortAddr}</td></tr>
                    </table>
                </div>
                <div style="font-size:0.75rem; color:var(--accent-red); margin-bottom:14px; line-height:1.4;">
                    ⛔ ${isKo ? '송금 후에는 되돌릴 수 없습니다. 주소를 다시 한 번 확인하세요.' : 'This cannot be reversed after sending. Double-check the address.'}
                </div>
                <label style="display:flex; align-items:flex-start; gap:8px; margin-bottom:14px; cursor:pointer; font-size:0.75rem; color:var(--text-secondary); line-height:1.4;">
                    <input type="checkbox" id="uw-ext-agree" onchange="document.getElementById('uw-ext-confirm-submit').disabled = !this.checked;" style="margin-top:2px; width:16px; height:16px; accent-color:var(--accent-gold);">
                    <span>${isKo ? '상기 주소와 금액을 다시 확인했습니다. 맞습니다.' : 'I have double-checked the address and amount. They are correct.'}</span>
                </label>
                <button id="uw-ext-confirm-submit" class="btn-primary" style="width:100%; padding:14px; background:var(--accent-red);" disabled onclick="uwExecuteExternalMove()">${isKo ? '확인했습니다 — 송금' : 'Confirm & Send'}</button>
                <button class="btn-outline" style="width:100%; padding:12px; margin-top:8px; border-color:var(--border-light); color:white;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    mEl.classList.remove('hidden');
};

window.uwExecuteExternalMove = async function() {
    const isKo = state.currentLang === 'ko';
    const amount = parseFloat(document.getElementById('uw-ext-amount')?.value);
    const address = (document.getElementById('uw-ext-address')?.value || '').trim();
    closeModal();
    showToast(isKo ? '송금 처리 중...' : 'Sending...');
    try {
        const res = await apiCall('/api/wallet/usdt-withdraw', 'POST', { amount, to_address: address });
        showToast('✅ ' + (res.message || (isKo ? '완료' : 'Done')));
        setTimeout(() => { window.lastRenderedView = null; window.renderView && window.renderView('wallet'); }, 2000);
    } catch (e) {
        showToast(e.message || 'Error');
    }
};

window.uwConfirmP2P = async function() {
    const isKo = state.currentLang === 'ko';
    const recipient = (document.getElementById('uw-p2p-recipient')?.value || '').trim();
    const amount = parseFloat(document.getElementById('uw-p2p-amount')?.value || 0);
    if (!recipient) { showToast(isKo ? '수신자를 입력하세요.' : 'Enter a recipient.'); return; }
    if (!amount || amount <= 0) { showToast(isKo ? '금액을 입력하세요.' : 'Enter a valid amount.'); return; }

    const m = document.getElementById('modal-container');
    const amt = amount;
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:440px;">
                <h2 style="color:var(--accent-red); display:flex; align-items:center; gap:8px;">⚠️ ${isKo ? '온체인 전송 재확인' : 'Confirm On-chain Send'}</h2>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.5; margin:12px 0;">
                    ${isKo ? '회원님의 USDT 밸런스에서 8%(TeloX 5% + 센터 3%) 수수료가 차감된 상태로 수신자에게 송금됩니다. 되돌릴 수 없습니다.' : 'USDT will be sent from your balance with an 8% fee (TeloX 5% + Center 3%) applied. This cannot be reversed.'}
                </p>
                <div style="background:var(--bg-tertiary); border-radius:8px; padding:14px; margin-bottom:16px;">
                    <table style="width:100%; border-collapse:collapse; font-size:0.8rem;">
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '수신자' : 'Recipient'}</td><td style="text-align:right; font-weight:700; word-break:break-all; max-width:180px;">${recipient}</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '금액' : 'Amount'}</td><td style="text-align:right; font-weight:800; color:var(--accent-gold);">${fmt(amount, 2)} USDT</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '수수료 (8%)' : 'Fee (8%)'}</td><td style="text-align:right; font-weight:700; color:var(--accent-red);">-${fmt(amount * 0.08, 2)} USDT</td></tr>
                        <tr><td style="padding:6px 0; color:var(--text-secondary);">${isKo ? '총 차감' : 'Total Deduction'}</td><td style="text-align:right; font-weight:700; color:var(--accent-red);">${fmt(amount * 1.08, 2)} USDT</td></tr>
                    </table>
                </div>
                <label style="display:flex; align-items:flex-start; gap:8px; margin-bottom:14px; cursor:pointer; font-size:0.75rem; color:var(--text-secondary); line-height:1.4;">
                    <input type="checkbox" id="uw-p2p-agree" onchange="document.getElementById('uw-p2p-confirm-submit').disabled = !this.checked;" style="margin-top:2px; width:16px; height:16px; accent-color:var(--accent-gold);">
                    <span>${isKo ? '수신자와 금액을 다시 확인했습니다. 전송에 동의합니다.' : 'I confirm the recipient and amount and agree to send.'}</span>
                </label>
                <button id="uw-p2p-confirm-submit" class="btn-primary" style="width:100%; padding:14px; background:var(--accent-red);" disabled onclick="uwSubmitP2P()">${isKo ? '확인 — 전송' : 'Confirm & Send'}</button>
                <button class="btn-outline" style="width:100%; padding:12px; margin-top:8px; border-color:var(--border-light); color:white;" onclick="closeModal()">${ko ? '취소' : 'Cancel'}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.uwSubmitP2P = async function() {
    const isKo = state.currentLang === 'ko';
    const recipient = (document.getElementById('uw-p2p-recipient')?.value || '').trim();
    const amount = parseFloat(document.getElementById('uw-p2p-amount')?.value || 0);
    closeModal();
    showToast(isKo ? '전송 처리 중...' : 'Sending...');
    try {
        const res = await apiCall('/api/wallet/usdt-internal-payout', 'POST', { amount, recipient });
        showToast('✅ ' + (res.message || 'OK'));
        await window.fetchCurrentUser && window.state && (window.lastRenderedView = null);
        if (window.renderView) window.renderView('wallet');
    } catch (e) {
        showToast(e.message || 'Error');
    }
};

function _insert(container, html) {
    var payout = container.querySelector('#payout-requests-container');
    var exist = document.getElementById('usdt-wallet-root-container');
    if (exist) exist.remove();
    var div = document.createElement('div');
    div.id = 'usdt-wallet-root-container';
    div.innerHTML = html;
    if (payout && payout.parentNode) {
        payout.parentNode.insertBefore(div, payout.nextSibling);
    } else {
        container.insertAdjacentHTML('beforeend', html);
    }
}

// Keep these existing functions but fix TRC-20 red → brown
window.showUsdtNetworkPicker = function() {
    const isKo = state.currentLang === 'ko';
    const tc = '#c78b4a', bc = '#F0B90B';
    const tbg = 'rgba(199,139,74,0.12)', bbg = 'rgba(240,185,11,0.12)';
    const tbrd = 'rgba(199,139,74,0.35)', bbrd = 'rgba(240,185,11,0.35)';
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:500px; text-align:center;">
                <h2 style="color:var(--accent-gold); font-size:1.3rem;">🌐 ${isKo ? 'USDT 네트워크 선택' : 'Choose USDT Network'}</h2>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.6; margin:14px 0; text-align:left; background:rgba(59,130,246,0.05); border:1px solid rgba(59,130,246,0.2); border-radius:8px; padding:12px;">
                    ${isKo
                        ? 'TeloX USDT 지갑은 아래 두 네트워크 중 하나로 발급됩니다. 발급 후에는 네트워크를 변경할 수 없으니 신중히 선택하세요.'
                        : 'Your TeloX USDT wallet will be issued on one of the two networks below. The network cannot be changed after issuance.'}
                </p>
                <div style="display:flex; flex-direction:column; gap:10px; margin-bottom:16px;">
                    <div onclick="requestWalletFromDashboard('TRC-20')" style="cursor:pointer; text-align:left; padding:14px; border-radius:10px; border:1px solid ${tbrd}; background:rgba(199,139,74,0.04);" onmouseover="this.style.borderColor='${tc}'" onmouseout="this.style.borderColor='${tbrd}'">
                        <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">
                            <span style="font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:10px; background:${tbg}; color:${tc}; border:1px solid ${tbrd};">TRC-20</span>
                            <span style="font-weight:700; color:white; font-size:0.9rem;">${isKo ? '트론 네트워크' : 'Tron Network'}</span>
                        </div>
                        <div style="font-size:0.75rem; color:var(--text-secondary); line-height:1.5;">
                            ${isKo
                                ? '가장 널리 사용되는 USDT 네트워크입니다. 수수료가 낮고 대부분의 거래소와 지갑을 지원합니다. 입금 주소는 <strong>T</strong>로 시작합니다.'
                                : 'The most widely used USDT network. Low fees and supported by most exchanges and wallets. Address starts with <strong>T</strong>.'}
                        </div>
                    </div>
                    <div onclick="requestWalletFromDashboard('BEP-20')" style="cursor:pointer; text-align:left; padding:14px; border-radius:10px; border:1px solid ${bbrd}; background:rgba(240,185,11,0.04);" onmouseover="this.style.borderColor='${bc}'" onmouseout="this.style.borderColor='${bbrd}'">
                        <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">
                            <span style="font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:10px; background:${bbg}; color:${bc}; border:1px solid ${bbrd};">BEP-20</span>
                            <span style="font-weight:700; color:white; font-size:0.9rem;">${isKo ? 'BNB 스마트 체인' : 'BNB Smart Chain'}</span>
                        </div>
                        <div style="font-size:0.75rem; color:var(--text-secondary); line-height:1.5;">
                            ${isKo
                                ? '바이낸스 생태계 기반 네트워크입니다. 입금 주소는 <strong>0x</strong>로 시작하며, BNB 지갑과 호환됩니다.'
                                : 'Based on the BNB ecosystem. Address starts with <strong>0x</strong> and is compatible with BNB wallets.'}
                        </div>
                    </div>
                </div>
                <button class="btn-secondary" style="width:100%; padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.requestWalletFromDashboard = async function(network) {
    const isKo = state.currentLang === 'ko';
    const chosenNetwork = network || 'TRC-20';
    try {
        const resp = await apiCall('/api/profile/request-wallet-address', 'POST', { network: chosenNetwork });
        if (resp && resp.usdt_wallet_status === 'REQUESTED') {
            if (chosenNetwork === 'BEP-20') state.user.usdt_bep20_wallet_status = 'REQUESTED';
            else state.user.usdt_wallet_status = 'REQUESTED';
            showWalletIssuancePaymentModal(resp.corporate_wallet_address || null, resp.external_from_address || '', chosenNetwork);
            return;
        }
        state.user.usdt_wallet_status = 'APPROVED';
        if (chosenNetwork === 'BEP-20') state.user.usdt_bep20_wallet_status = 'APPROVED';
        if (resp && resp.bnb_setup && typeof resp.bnb_setup === 'object') {
            if (resp.bnb_setup.success) {
                showWalletBnbSetupModal(chosenNetwork, resp.bnb_setup);
            } else {
                showToast((resp.warning || resp.bnb_setup.error || ''));
            }
        } else {
            showToast(isKo ? '지갑이 자동으로 발급 및 활성화되었습니다!' : 'USDT Wallet has been automatically issued and activated!');
        }
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message);
        if (e.message && e.message.indexOf('external') !== -1) {
            showWalletIssuancePaymentModal(null, '', chosenNetwork);
        }
    }
};

window.showWalletBnbSetupModal = function(network, bnbInfo) {
    const isKo = state.currentLang === 'ko';
    const cn = network || 'BEP-20';
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">' +
        '<div class="modal-content" style="max-width:440px; text-align:center;">' +
            '<h2 style="color:#F0B90B;">⚡ ' + (isKo ? 'BEP-20 지갑 및 BNB 가스 설정 완료' : 'BEP-20 Wallet + BNB Gas Funded') + '</h2>' +
            '<div style="margin:12px 0; display:flex; justify-content:center;">' +
                '<span style="font-size:0.72rem; font-weight:700; padding:3px 10px; border-radius:10px; background:rgba(240,185,11,0.12); color:#F0B90B; border:1px solid rgba(240,185,11,0.35);">' + cn + '</span>' +
            '</div>' +
            '<p style="font-size:0.85rem; line-height:1.6; margin:16px 0; color:var(--text-secondary); text-align:left; background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:12px;">' +
                (isKo
                    ? '· <strong>새 BEP-20 지갑</strong>이 발급되었습니다.<br>· 현금 지갑에서 <strong>$50.00</strong> 차감 (처리 수수료 <strong>$' + (bnbInfo.processing_fee || 5).toFixed(2) + '</strong>)<br>· <strong>' + (bnbInfo.bnb_amount || 0).toFixed(6) + ' BNB</strong> (≈$' + (bnbInfo.bnb_usd_value || 45).toFixed(2) + ') @ $' + (bnbInfo.bnb_price || 0).toFixed(2) + '가 새 지갑에 충전되었습니다.<br>· 이제 BNB로 BSC 가스비를 내고 USDT(BEP-20) 거래를 할 수 있습니다.'
                    : '· Your new <strong>BEP-20 wallet</strong> has been issued.<br>· <strong>$50.00</strong> deducted from your Cash Wallet (processing fee <strong>$' + (bnbInfo.processing_fee || 5).toFixed(2) + '</strong>)<br>· <strong>' + (bnbInfo.bnb_amount || 0).toFixed(6) + ' BNB</strong> (≈$' + (bnbInfo.bnb_usd_value || 45).toFixed(2) + ') @ $' + (bnbInfo.bnb_price || 0).toFixed(2) + ' funded into your new wallet.<br>· You can now send USDT (BEP-20) using BNB for BSC network gas.') +
            '</p>' +
            '<div style="background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:10px; margin-bottom:14px;">' +
                '<div style="font-size:0.68rem; color:var(--text-secondary); margin-bottom:5px; text-transform:uppercase; letter-spacing:1px;">' + (isKo ? '새 BEP-20 지갑 주소' : 'Your New BEP-20 Address') + '</div>' +
                '<code style="font-family:monospace; font-size:0.75rem; color:#F0B90B; word-break:break-all;">' + (bnbInfo.address || '') + '</code>' +
            '</div>' +
            '<button class="btn-primary" style="width:100%; padding:12px; background:#F0B90B; border:none; color:#000; font-weight:800;" onclick="closeModal()">' + (isKo ? '확인' : 'Got it') + '</button>' +
            '<button class="modal-close" onclick="closeModal()">&times;</button>' +
        '</div>' +
    '</div>';
    m.classList.remove('hidden');
};

window.showWalletIssuancePaymentModal = function(corporateAddress, existingExternalFrom, network) {
    const isKo = state.currentLang === 'ko';
    const cn = network || 'TRC-20';
    const bep = cn === 'BEP-20';
    const color = bep ? '#F0B90B' : '#c78b4a';
    const bg = bep ? 'rgba(240,185,11,0.12)' : 'rgba(199,139,74,0.12)';
    const bd = bep ? 'rgba(240,185,11,0.35)' : 'rgba(199,139,74,0.35)';
    const corp = corporateAddress || (bep ? '0x1D30e1F7B3E5EC6F061A1B463e0dEe4b12A10174' : 'TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu');
    const m = document.getElementById('modal-container');
    const ph = bep ? '0x...' : 'T...';
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:500px; text-align:center;">
                <h2 style="color:var(--accent-gold); font-size:1.3rem;">💳 ${isKo ? 'USDT 지갑 발급 — 외부 입금' : 'Wallet Issuance — External Deposit'}</h2>
                <div style="margin:12px 0; display:flex; justify-content:center;">
                    <span style="font-size:0.72rem; font-weight:700; padding:3px 10px; border-radius:10px; background:${bg}; color:${color}; border:1px solid ${bd};">${cn}</span>
                </div>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.6; margin:14px 0; text-align:left; background:rgba(255,183,77,0.05); border:1px solid rgba(255,183,77,0.2); border-radius:8px; padding:12px;">
                    ${isKo
                        ? '잔액이 <strong>$100 미만</strong>이므로, 외부 지갑에서 회사 지갑으로 <strong>$110.00 USDT(' + cn + ')</strong>를 보내면 지갑을 발급받을 수 있습니다.<br><br>· 발급 완료 시 <strong>현금 지갑</strong>에 <strong>$100.00</strong> 충전<br>· <strong>$10.00</strong>는 회사 지갑 설정 수수료'
                        : 'Your balance is <strong>below $100</strong>. Send <strong>$110.00 USDT (' + cn + ')</strong> from your external wallet to the corporate wallet.<br><br>· <strong>$100.00</strong> credited to your <strong>Cash Wallet</strong> upon issuance<br>· <strong>$10.00</strong> corporate wallet setup fee'}
                </p>
                <div style="background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:12px; margin-bottom:12px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:6px; text-transform:uppercase; letter-spacing:1px;">${isKo ? '회사 USDT 지갑 주소 (' + cn + ')' : 'Corporate Wallet (' + cn + ')'}</div>
                    <div style="display:flex; align-items:center; gap:6px;">
                        <code style="font-family:monospace; font-size:0.75rem; color:var(--accent-gold); word-break:break-all; flex:1;">${corp}</code>
                        <button class="icon-btn" style="padding:4px 8px; font-size:0.7rem; border:1px solid var(--border-light); border-radius:5px; cursor:pointer;" onclick="copyText('${corp}')">📋</button>
                    </div>
                </div>
                <div style="margin-bottom:14px; text-align:left;">
                    <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:6px;">${isKo ? '보낼 외부 지갑 주소 (' + cn + ')' : 'Your External ' + cn + ' Address'}</label>
                    <input type="text" id="issuance-external-from" value="${existingExternalFrom || ''}" placeholder="${ph}" style="width:100%; padding:12px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.9rem; box-sizing:border-box;">
                </div>
                <button class="btn-primary" style="width:100%; padding:12px; background:var(--accent-gold); border:none; color:black; font-weight:700; border-radius:6px; cursor:pointer;" onclick="submitWalletIssuancePayment('${cn}')">
                    ${isKo ? '발급 신청 및 결제 정보 제출' : 'Submit Issuance & Payment Info'}
                </button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.submitWalletIssuancePayment = async function(network) {
    const isKo = state.currentLang === 'ko';
    const cn = network || 'TRC-20';
    const externalFrom = (document.getElementById('issuance-external-from') || {}).value || '';
    try {
        const resp = await apiCall('/api/profile/request-wallet-address', 'POST', { network: cn, external_from_address: externalFrom.trim() });
        if (resp && resp.usdt_wallet_status === 'REQUESTED') {
            if (cn === 'BEP-20') state.user.usdt_bep20_wallet_status = 'REQUESTED';
            else state.user.usdt_wallet_status = 'REQUESTED';
            showWalletIssuancePendingModal(resp.amount_required || 110, cn);
            return;
        }
        state.user.usdt_wallet_status = 'APPROVED';
        if (cn === 'BEP-20') state.user.usdt_bep20_wallet_status = 'APPROVED';
        if (resp && resp.bnb_setup && typeof resp.bnb_setup === 'object' && resp.bnb_setup.success) {
            showWalletBnbSetupModal(cn, resp.bnb_setup);
        } else {
            showToast(isKo ? '지갑이 자동으로 발급 및 활성화되었습니다!' : 'USDT Wallet has been automatically issued and activated!');
        }
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message);
    }
};

window.showWalletIssuancePendingModal = function(amountRequired, network) {
    const isKo = state.currentLang === 'ko';
    const cn = network || 'TRC-20';
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop" onclick="if(event.target === this) closeModal()">' +
        '<div class="modal-content" style="max-width:420px; text-align:center;">' +
            '<h2 style="color:var(--accent-gold);">⏳ ' + (isKo ? '지갑 발급 대기 중' : 'Wallet Issuance Pending') + '</h2>' +
            '<p style="font-size:0.85rem; line-height:1.6; margin:16px 0; color:var(--text-secondary);">' +
                (isKo
                    ? '발급 신청이 접수되었습니다.<br><br><strong>잊지 마세요:</strong> 외부 지갑에서 회사 지갑으로 <strong>$' + amountRequired.toFixed(2) + ' USDT(' + cn + ')</strong>를 보내셔야 발급이 진행됩니다. 입금 확인 후 관리자가 지갑을 발급해 드립니다.'
                    : 'Your request has been submitted.<br><br><strong>Important:</strong> send <strong>$' + amountRequired.toFixed(2) + ' USDT (' + cn + ')</strong> from your external wallet to the corporate wallet. Once verified, admin will issue your wallet.') +
            '</p>' +
            '<button class="btn-primary" style="width:100%; padding:12px; margin-top:10px;" onclick="closeModal()">' + (isKo ? '확인' : 'Got it') + '</button>' +
            '<button class="modal-close" onclick="closeModal()">&times;</button>' +
        '</div>' +
    '</div>';
    m.classList.remove('hidden');
};

window._registerExternalWallet = async function() {
    const isKo = state.currentLang === 'ko';
    const addr = (document.getElementById('register-external-address') || {}).value || '';
    if (!addr) { showToast(isKo ? '지갑 주소를 입력하세요.' : 'Please enter a wallet address.'); return; }
    const isTrc20 = addr.length === 34 && addr[0] === 'T';
    const isBep20 = addr.startsWith('0x') && addr.length === 42;
    if (!isTrc20 && !isBep20) {
        showToast(isKo ? '올바른 TRC-20(T...) 또는 BEP-20(0x...) 주소를 입력하세요.' : 'Please enter a valid TRC-20 (T...) or BEP-20 (0x...) address.');
        return;
    }
    try {
        await apiCall('/api/profile/wallet-address', 'PUT', { usdt_wallet_address: addr.trim() });
        showToast(isKo ? '외부 지갑 주소가 등록되었습니다!' : 'External wallet address registered!');
        state.user.usdt_wallet_address = addr.trim();
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message || (isKo ? '등록 실패' : 'Registration failed'));
    }
};
