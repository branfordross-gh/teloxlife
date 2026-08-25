/* Unified Withdraw Wizard — single tidy payout flow.
   Replaces: Request USDT Payout / Cash→USDT Exchange / External Move / On-chain P2P entries. */
(function () {
    const EX_PCT = 0.02;

    function _t(isKo, ko, en) { return isKo ? ko : en; }

    function fmtUsd(v) {
        const n = Number(v);
        return (isFinite(n) ? n : 0).toFixed(2);
    }

    window.openUnifiedWithdraw = async function () {
        const isKo = (window.state && state.currentLang === 'ko');
        const u = (window.state && state.user) || {};
        const usdtBal = Number(u.crypto_wallet || 0);
        const cashBal = Number(u.cash_wallet || 0);

        const fee = window._uwFeeInfo || await apiCall('/api/wallet/usdt-withdraw-fee').catch(() => ({
            fee_usdt: 5.00, min_withdrawal: 100, internal_fee_pct: 8,
            gas_fee_trc20: 7.00, gas_fee_bep20: 1.50
        }));
        window._uwFeeInfo = fee;
        const MIN = fee.min_withdrawal || 100;
        const FLAT = fee.fee_usdt || 5.0;
        const GAS_TRC = fee.gas_fee_trc20 || 7.0;
        const GAS_BEP = fee.gas_fee_bep20 || 1.5;
        const INT_PCT = (fee.internal_fee_pct != null ? fee.internal_fee_pct : 8) / 100;

        const m = document.getElementById('modal-container');
        m.innerHTML = '<div class="modal-backdrop"><div class="modal-content" style="max-height:90vh; overflow-y:auto; width:95%; max-width:520px; padding:18px;">'
            + '<h2 style="margin-bottom:4px;">🚀 ' + _t(isKo, '통합 출금', 'Withdraw') + '</h2>'
            + '<div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:12px;">'
            + _t(isKo, '한 번의 절차로 출금하세요. USDT 잔액을 우선 사용하고, 부족분은 현금 지갑에서 자동 교환됩니다(2% 수수료).'
                     , 'One process for all payouts. Your USDT balance is used first; any shortfall is auto-exchanged from your Cash Wallet (2% fee).')
            + '</div>'
            + '<div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px;">'
            +   '<span style="background:rgba(199,139,74,0.12); border:1px solid rgba(199,139,74,0.35); padding:6px 10px; border-radius:8px; font-size:0.78rem;">🪙 USDT: <strong>' + fmtUsd(usdtBal) + '</strong></span>'
            +   '<span style="background:rgba(255,255,255,0.05); border:1px solid var(--border-light); padding:6px 10px; border-radius:8px; font-size:0.78rem;">💵 ' + _t(isKo, '현금', 'Cash') + ': <strong>$' + fmtUsd(cashBal) + '</strong></span>'
            + '</div>'

            + '<div style="font-size:0.72rem; font-weight:700; color:var(--text-secondary); margin-bottom:6px;">' + _t(isKo, '1. 어디로 보낼까요?', '1. Destination') + '</div>'
            + '<div id="uw-dest-cards">'
            +   uwDestCard('external', '🔗', _t(isKo, '내 외부 지갑 (온체인)', 'My external wallet (on-chain)'), _t(isKo, 'TRC-20 / BEP-20 즉시 송금', 'TRC-20 / BEP-20 instant transfer'))
            +   uwDestCard('member', '👤', _t(isKo, '텔로엑스 회원 (온체인 P2P)', 'Another TeloX member (on-chain P2P)'), _t(isKo, '동일 회원 간 송금', 'Member-to-member transfer'))
            +   uwDestCard('offline', '💵', _t(isKo, '현금 지급 (관리자 승인)', 'Cash payout — admin approval'), _t(isKo, '오프라인 수동 지급 신청', 'Manual offline payout request'))
            + '</div>'

            + '<div style="font-size:0.72rem; font-weight:700; color:var(--text-secondary); margin:12px 0 6px;">' + _t(isKo, '2. 금액 및 대상', '2. Amount & target') + '</div>'
            + '<input type="number" id="uw-amount" min="' + MIN + '" step="0.01" placeholder="' + _t(isKo, '금액 (최소 $' + MIN + ')', 'Amount (min $' + MIN + ')') + '" oninput="uwUpdatePreview()" '
            +   'style="width:100%; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:1rem; margin-bottom:8px;">'
            + '<input type="text" id="uw-address" placeholder="' + _t(isKo, '외부 지갑 주소 (T… 또는 0x…)', 'External wallet address (T… or 0x…)') + '" oninput="uwUpdatePreview()" '
            +   'style="width:100%; padding:11px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem; margin-bottom:8px; display:none;">'
            + '<input type="text" id="uw-recipient" placeholder="' + _t(isKo, '받는 회원 (이메일/텔로엑스 ID)', 'Recipient (email / TeloX ID)') + '" oninput="uwUpdatePreview()" '
            +   'style="width:100%; padding:11px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem; margin-bottom:8px; display:none;">'

            + '<div id="uw-preview" style="font-size:0.75rem; color:var(--text-secondary); background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:10px 12px; margin-bottom:12px; min-height:20px;"></div>'
            + '<button id="uw-go" class="btn-primary" style="width:100%; padding:13px; font-weight:800;" onclick="uwSubmit()">🚀 ' + _t(isKo, '출금 실행', 'Confirm & Withdraw') + '</button>'
            + '<button class="modal-close" onclick="closeModal()">&times;</button>'
            + '</div></div>';
        m.classList.remove('hidden');

        window._uwDest = 'external';
        uwHighlightDest();
    };

    function uwDestCard(val, icon, title, sub) {
        return '<label data-dest="' + val + '" onclick="uwPickDest(\'' + val + '\')" style="display:flex; align-items:center; gap:10px; padding:10px 12px; border:1px solid var(--border-light); border-radius:8px; cursor:pointer; margin-bottom:6px;">'
            + '<span style="font-size:1.1rem;">' + icon + '</span>'
            + '<span><span style="font-size:0.8rem; font-weight:700; display:block;">' + title + '</span>'
            + '<span style="font-size:0.68rem; color:var(--text-secondary);">' + sub + '</span></span>'
            + '</label>';
    }

    window.uwPickDest = function (val) {
        window._uwDest = val;
        uwHighlightDest();
        uwUpdatePreview();
    };

    window.uwHighlightDest = function () {
        document.querySelectorAll('#uw-dest-cards label').forEach(el => {
            const active = el.getAttribute('data-dest') === window._uwDest;
            el.style.borderColor = active ? 'var(--accent-gold)' : 'var(--border-light)';
            el.style.background = active ? 'rgba(212,175,55,0.08)' : 'transparent';
        });
        const isExt = window._uwDest === 'external';
        const isMem = window._uwDest === 'member';
        const addr = document.getElementById('uw-address');
        const rcpt = document.getElementById('uw-recipient');
        if (addr) addr.style.display = isExt ? 'block' : 'none';
        if (rcpt) rcpt.style.display = isMem ? 'block' : 'none';
    };

    window.uwUpdatePreview = async function () {
        const isKo = (window.state && state.currentLang === 'ko');
        const el = document.getElementById('uw-preview');
        if (!el) return;
        const amt = parseFloat((document.getElementById('uw-amount') || {}).value || 0);
        if (!amt || amt <= 0) { el.innerHTML = _t(isKo, '금액을 입력하세요.', 'Enter an amount.'); return; }
        const u = (window.state && state.user) || {};
        const usdtBal = Number(u.crypto_wallet || 0);
        const cashBal = Number(u.cash_wallet || 0);
        const fee = window._uwFeeInfo || {};
        const MIN = fee.min_withdrawal || 100;
        const dest = window._uwDest;

        let required = 0, rows = [];
        if (dest === 'external') {
            const addr = ((document.getElementById('uw-address') || {}).value || '').trim();
            const isBep = addr.indexOf('0x') === 0 && addr.length === 42;
            const isTrc = addr.length === 34 && addr[0] === 'T';
            const gas = isBep ? (fee.gas_fee_bep20 || 1.5) : (fee.gas_fee_trc20 || 7.0);
            required = amt + (fee.fee_usdt || 5.0) + gas;
            rows.push(_t(isKo, '수취 금액', 'They receive') + ': <strong>$' + fmtUsd(amt) + '</strong>');
            rows.push(_t(isKo, '고정 수수료', 'Flat fee') + ': $' + fmtUsd(fee.fee_usdt || 5.0)
                + ' | ' + _t(isKo, '가스', 'Gas') + ': $' + fmtUsd(gas) + (isBep || isTrc ? '' : ' ⚠️'));
            rows.push('<span style="color:#F0B90B;">BEP-20</span>/<span style="color:#c78b4a;">TRC-20</span>: '
                + (isTrc ? 'TRC-20 ✓' : isBep ? 'BEP-20 ✓' : _t(isKo, '주소 형식 확인 필요', 'check address format')));
        } else if (dest === 'member') {
            required = amt * (1 + (fee.internal_fee_pct != null ? fee.internal_fee_pct : 8) / 100);
            rows.push(_t(isKo, '받는 회원 수취액', 'Recipient gets') + ': <strong>$' + fmtUsd(amt) + '</strong>');
            rows.push(_t(isKo, '내부 수수료', 'Internal fee') + ' (' + ((fee.internal_fee_pct || 8)) + '%): -$' + fmtUsd(required - amt));
        } else {
            required = amt;
            rows.push(_t(isKo, '신청 금액', 'Requested amount') + ': <strong>$' + fmtUsd(amt) + '</strong>');
            rows.push(_t(isKo, '관리자 오프라인 승인 후 지급됩니다. 승인된 온체인 지갑이 있으면 즉시 자동 송금됩니다.', 'Paid offline after admin approval. With an approved on-chain wallet it is sent automatically instead.'));
        }

        if (amt < MIN) rows.push('<span style="color:var(--accent-red);">⚠️ ' + _t(isKo, '최소 출금 금액은 $' + MIN + '입니다.', 'Minimum withdrawal is $' + MIN + '.') + '</span>');

        let fundingRow = '';
        if (dest !== 'offline') {
            const shortfall = Math.max(0, required - usdtBal);
            const cashUse = shortfall > 0 ? (shortfall / (1 - EX_PCT)) : 0;
            if (cashUse > 0) {
                fundingRow = _t(isKo, 'USDT 부족분을 현금에서 자동 교환', 'Auto-exchange from cash for USDT shortfall')
                    + ': $' + fmtUsd(cashUse) + ' (' + _t(isKo, '2% 수수료 포함', 'incl. 2% fee') + ')';
                if (cashUse > cashBal) fundingRow += ' <span style="color:var(--accent-red);">— ' + _t(isKo, '현금 잔액 부족', 'insufficient cash') + '</span>';
            } else {
                fundingRow = '✓ ' + _t(isKo, 'USDT 잔액으로 충분', 'Covered by USDT balance');
            }
            rows.push(fundingRow);
        }

        el.innerHTML = rows.map(r => '· ' + r).join('<br>');
    };

    window.uwSubmit = async function () {
        const isKo = (window.state && state.currentLang === 'ko');
        const amt = parseFloat((document.getElementById('uw-amount') || {}).value || 0);
        const dest = window._uwDest;
        try {
            let r;
            if (dest === 'offline') {
                r = await apiCall('/api/wallet/request-payout', 'POST', { amount: amt });
                showToast(r.message || (isKo ? '출금 요청이 제출되었습니다.' : 'Payout request submitted.'));
            } else {
                const payload = { amount: amt, destination_type: dest };
                if (dest === 'external') payload.to_address = ((document.getElementById('uw-address') || {}).value || '').trim();
                else payload.recipient = ((document.getElementById('uw-recipient') || {}).value || '').trim();
                r = await apiCall('/api/wallet/unified-withdraw', 'POST', payload);
                let msg = r.message || (isKo ? '출금이 처리되었습니다.' : 'Withdrawal processed.');
                if (r.tx_hash && r.tx_hash !== 'manual' && r.tx_hash !== 'pending_trx') {
                    const isBep = (r.network === 'BEP-20');
                    const url = isBep ? 'https://bscscan.com/tx/' + r.tx_hash : 'https://tronscan.org/#/transaction/' + r.tx_hash;
                    msg += '<br><a href="' + url + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:600;">🔍 TronScan/BscScan</a>';
                }
                showToast(msg);
            }
            closeModal();
            if (window.fetchCurrentUser) { try { await window.fetchCurrentUser(); } catch (_e) {} }
            state.lastRenderedView = null;
            await renderView('wallet');
            if (typeof renderUsdtWallet === 'function') { try { await renderUsdtWallet(); } catch (_e) {} }
        } catch (e) {
            showToast(e.message || 'Error');
        }
    };
})();
