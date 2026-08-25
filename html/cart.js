window.addToCart = (prod, qty = 1) => {
    qty = parseInt(qty);
    const ex = state.cart.find(c => c.product_id === prod.id);
    if (ex) {
        ex.quantity += qty;
    } else {
        state.cart.push({ product_id: prod.id, name: prod.name_en, price: prod.price, quantity: qty });
    }
    saveCart();
    showToast(`${qty} x ${prod.name_en} added!`);
    updateCartBadge();
};

window.removeFromCart = (index) => {
    if (typeof index === 'string') {
        state.cart = state.cart.filter(c => c.product_id !== index);
    } else {
        state.cart.splice(index, 1);
    }
    saveCart();
    updateCartBadge();

    // Reset render state to force a clean redraw of the cart view
    state.lastRenderedView = null;
    navigateTo('cart');
    UI.requestUpdate();
};

window.updateQty = (pid, d) => {
    const it = state.cart.find(c => c.product_id === pid);
    if (!it) return;
    it.quantity += d;
    if (it.quantity < 1) removeFromCart(pid);
    else saveCart();
    updateCartBadge();
    if (state.currentView === 'cart') UI.requestUpdate();
};

window.updateCartBadge = () => {
    const b = document.getElementById('cart-badge');
    if (b) {
        const c = getCartCount();
        b.textContent = c;
        b.style.display = c > 0 ? 'flex' : 'none';
    }
};

window.renderCart = (c) => {
    if (!state.cart.length) { 
        c.innerHTML = `<div class="view-title">🛒 Cart</div><div class="empty-state"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48"><circle cx="9" cy="21" r="1" /><circle cx="20" cy="21" r="1" /><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6" /></svg><p>${t('cartEmpty')}</p><button class="btn-primary" style="margin-top:20px" onclick="navigateTo('store')">${t('continueShopping')}</button></div>`; 
    } else {
        let html = `<div class="view-title">🛒 ${t('viewCart')}</div><div class="card">`;
        state.cart.forEach((item, index) => {
            const product = window._products.find(p => p.id === item.product_id);
            const name = product ? product.name_en : item.name || `Product #${item.product_id}`;
            const price = product ? product.price : item.price || 0;
            html += `<div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border-light); padding:10px 0;">
                <div>
                    <div style="font-weight:600;">${name}</div>
                    <div style="font-size:0.8rem; color:var(--text-secondary);">$${fmt(price)} x ${item.quantity}</div>
                </div>
                <div style="display:flex; align-items:center; gap:10px;">
                    <div style="font-weight:700;">$${fmt(price * item.quantity)}</div>
                    <button class="btn-outline" style="padding:4px 8px; border-color:var(--accent-red); color:var(--accent-red);" onclick="removeFromCart(${index})">🗑️</button>
                </div>
            </div>`;
        });
        
        const total = getCartTotal();
        html += `<div style="display:flex; justify-content:space-between; align-items:center; margin-top:20px; font-size:1.2rem; font-weight:bold;">
            <div>Total:</div>
            <div style="color:var(--accent-gold);">$${fmt(total)}</div>
        </div>`;

        html += `<button class="btn-primary" style="width:100%; margin-top:20px;" onclick="doCheckout()">${t('checkout')}</button></div>`;
        c.innerHTML = html;
    }
};

window.doCheckout = async () => {
    if (!state.user) { showModal('login'); return; }
    if (!state.cart.length) { showToast(t('cartEmpty')); return; }
    
    const total = getCartTotal();

    // Step 1: Fetch wallet balances and fee rates
    let walletInfo;
    try {
        walletInfo = await apiCall('/api/checkout/wallet-info', 'GET');
    } catch (e) {
        walletInfo = { cash_wallet_balance: 0, usdt_wallet_balance: 0, fee_rates: { cash_wallet: 0.15, usdt_wallet: 0.05, new_money: 0.07 } };
    }

    const cashBal = walletInfo.cash_wallet_balance || 0;
    const usdtBal = walletInfo.usdt_wallet_balance || 0;
    const feeRates = walletInfo.fee_rates || { cash_wallet: 0.15, usdt_wallet: 0.05, new_money: 0.07 };

    // Step 2: Show payment source selection modal
    showPaymentSourceModal(total, cashBal, usdtBal, feeRates, !!walletInfo.maintenance);
};

function showPaymentSourceModal(total, cashBal, usdtBal, feeRates, usdtPaused) {
    const w = document.createElement('div');
    w.id = 'checkout-modal-wrapper';

    // Calculate max usable amounts (amount + fee must fit in balance)
    const maxCash = Math.floor(cashBal / (1 + feeRates.cash_wallet) * 100) / 100;
    const maxUsdt = Math.floor(usdtBal / (1 + feeRates.usdt_wallet) * 100) / 100;
    const usdtDisabled = usdtPaused ? 'disabled' : '';
    const usdtNote = usdtPaused
        ? '<div style="font-size:0.75rem; color:var(--accent-gold); margin-top:6px;">🛠️ USDT wallet payments are paused during USDT system maintenance. Use Cash Wallet or New Money (Admin-confirmed).</div>'
        : '';

    w.innerHTML = `<div class="modal-backdrop" style="z-index:9999;">
        <div class="modal-content" style="max-width:480px; max-height:90vh; overflow-y:auto;">
            <h2 style="text-align:center; margin-bottom:5px;">${t('choosePaymentSource')}</h2>
            <p style="text-align:center; color:var(--text-secondary); font-size:0.85rem; margin-bottom:20px;">
                ${t('orderTotal')}: <strong style="color:var(--accent-gold);">$${fmt(total)}</strong>
            </p>
            
            ${usdtPaused ? '' : `
            <div style="border:1px solid var(--border-light); border-radius:10px; padding:14px; margin-bottom:12px; background:rgba(0,200,83,0.03);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-weight:700; font-size:0.95rem;">💎 ${t('usdtWallet')}</span>
                    <span style="font-size:0.75rem; padding:2px 8px; border-radius:12px; background:rgba(0,200,83,0.1); color:var(--accent-green);">${(feeRates.usdt_wallet * 100).toFixed(0)}% ${t('processingFee')}</span>
                </div>
                <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px;">
                    ${t('availableBalance')}: <strong>$${fmt(usdtBal)}</strong> (max usable: $${fmt(Math.min(maxUsdt, total))})
                </div>
                <input type="number" id="pay-usdt" value="0" min="0" max="${Math.min(maxUsdt, total).toFixed(2)}" step="0.01"
                    style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:var(--text-primary); font-size:1rem;"
                    oninput="recalcCheckout(${total}, ${maxCash}, ${maxUsdt}, ${feeRates.cash_wallet}, ${feeRates.usdt_wallet}, ${feeRates.new_money})">
            </div>`}

            <!-- Source 2: Cash Wallet -->
            <div style="border:1px solid var(--border-light); border-radius:10px; padding:14px; margin-bottom:12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-weight:700; font-size:0.95rem;">💵 ${t('cashWallet')}</span>
                    <span style="font-size:0.75rem; padding:2px 8px; border-radius:12px; background:rgba(212,175,55,0.1); color:var(--accent-gold);">${(feeRates.cash_wallet * 100).toFixed(0)}% ${t('processingFee')}</span>
                </div>
                <div style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px;">
                    ${t('availableBalance')}: <strong>$${fmt(cashBal)}</strong> (max usable: $${fmt(Math.min(maxCash, total))})
                </div>
                <input type="number" id="pay-cash" value="0" min="0" max="${Math.min(maxCash, total).toFixed(2)}" step="0.01"
                    style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:var(--text-primary); font-size:1rem;"
                    oninput="recalcCheckout(${total}, ${maxCash}, ${maxUsdt}, ${feeRates.cash_wallet}, ${feeRates.usdt_wallet}, ${feeRates.new_money})">
            </div>

            <!-- Source 3: New Money (auto-calculated remainder) -->
            <div style="border:1px solid var(--border-light); border-radius:10px; padding:14px; margin-bottom:16px; background:rgba(100,100,255,0.03);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-weight:700; font-size:0.95rem;">🏦 ${t('newMoney')}</span>
                    <span style="font-size:0.75rem; padding:2px 8px; border-radius:12px; background:rgba(100,100,255,0.1); color:#8888ff;">${(feeRates.new_money * 100).toFixed(0)}% ${t('processingFee')}</span>
                </div>
                <div id="new-money-display" style="font-size:1.1rem; font-weight:700; color:var(--text-primary);">$${fmt(total)}</div>
                <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:4px;">Auto-calculated: fills remaining after wallets</div>
            </div>

            <!-- Fee Breakdown Summary -->
            <div id="fee-summary" style="border:1px solid rgba(212,175,55,0.15); border-radius:10px; padding:14px; margin-bottom:20px; background:rgba(212,175,55,0.03);">
                <div style="font-weight:700; margin-bottom:10px; font-size:0.9rem;">${t('feeBreakdown')}</div>
                <div id="fee-detail-rows" style="font-size:0.82rem; color:var(--text-secondary);"></div>
                <div style="display:flex; justify-content:space-between; border-top:1px solid rgba(255,255,255,0.08); padding-top:8px; margin-top:8px; font-weight:700; font-size:1rem;">
                    <span>${t('totalCharged')}:</span>
                    <span id="total-charged-display" style="color:var(--accent-gold);">$${fmt(total)}</span>
                </div>
            </div>

            <div style="display:flex; gap:12px;">
                <button class="btn-secondary" style="flex:1; padding:12px; border-radius:8px;" onclick="document.getElementById('checkout-modal-wrapper').remove()">Cancel</button>
                <button class="btn-primary" id="confirm-checkout-btn" style="flex:1; padding:12px; border-radius:8px;" onclick="submitMultiSourceCheckout(${total})">${t('confirmPayment')}</button>
            </div>
        </div>
    </div>`;
    
    document.body.appendChild(w);
    
    // Initial calculation
    recalcCheckout(total, maxCash, maxUsdt, feeRates.cash_wallet, feeRates.usdt_wallet, feeRates.new_money);
}

window.recalcCheckout = (total, maxCash, maxUsdt, cashRate, usdtRate, newMoneyRate) => {
    const usdtInput = document.getElementById('pay-usdt');
    let payUsdt = usdtInput ? (parseFloat(usdtInput.value) || 0) : 0;
    let payCash = parseFloat(document.getElementById('pay-cash').value) || 0;

    // Clamp to max usable and total
    payUsdt = Math.min(payUsdt, maxUsdt, total);
    payCash = Math.min(payCash, maxCash, total - payUsdt);

    const payNewMoney = Math.max(0, total - payUsdt - payCash);

    // Update new money display
    document.getElementById('new-money-display').textContent = '$' + fmt(payNewMoney);

    // Calculate fees
    const feeCash = payCash * cashRate;
    const feeUsdt = payUsdt * usdtRate;
    const feeNewMoney = payNewMoney * newMoneyRate;
    const totalFees = feeCash + feeUsdt + feeNewMoney;
    const grandTotal = total + totalFees;

    // Build fee detail rows
    let rows = '';
    if (payUsdt > 0) {
        rows += `<div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <span>💎 USDT: $${fmt(payUsdt)} × ${(usdtRate * 100).toFixed(0)}%</span>
            <span>+$${fmt(feeUsdt)}</span>
        </div>`;
    }
    if (payCash > 0) {
        rows += `<div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <span>💵 Cash: $${fmt(payCash)} × ${(cashRate * 100).toFixed(0)}%</span>
            <span>+$${fmt(feeCash)}</span>
        </div>`;
    }
    if (payNewMoney > 0) {
        rows += `<div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <span>🏦 New Money: $${fmt(payNewMoney)} × ${(newMoneyRate * 100).toFixed(0)}%</span>
            <span>+$${fmt(feeNewMoney)}</span>
        </div>`;
    }
    rows += `<div style="display:flex; justify-content:space-between; margin-top:6px; padding-top:6px; border-top:1px dashed rgba(255,255,255,0.1);">
        <span>Subtotal fees:</span>
        <span>$${fmt(totalFees)}</span>
    </div>`;

    document.getElementById('fee-detail-rows').innerHTML = rows;
    document.getElementById('total-charged-display').textContent = '$' + fmt(grandTotal);

    // Status hint
    let corpHint = '';
    if (payNewMoney > 0) {
        const umail = (state.user && state.user.email) ? state.user.email : '';
        const prefill = (state.user && (state.user.trc20_address || state.user.bep20_address || state.user.usdt_wallet_address || state.user.usdt_bep20_wallet_address || '')) || '';
        corpHint = '<div style="margin-top:10px;padding:10px 12px;border-radius:8px;border:1px solid rgba(255,183,77,.25);background:rgba(255,183,77,.06);font-size:.72rem;line-height:1.7;text-align:left;color:var(--text-secondary);">' +
            '🏦 <strong style="color:var(--accent-gold);">External Payment Instructions</strong><br>' +
            '· Send <strong>$' + fmt(payNewMoney) + '</strong> in USDT<br>' +
            '· TRC-20: <code style="word-break:break-all;">TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE</code><br>' +
            '· BEP-20: <code style="word-break:break-all;">0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c</code><br>' +
            '· <strong>Enter the wallet address you will send FROM</strong> (TRC-20 T... or BEP-20 0x...) so your deposit is matched &amp; processed automatically:<br>' +
            '<input id="checkout-send-addr" type="text" value="' + prefill + '" placeholder="T... or 0x..." style="width:100%; margin-top:6px; padding:8px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:var(--text-primary); font-size:0.75rem; font-family:monospace;" />' +
            (umail ? '<div style="margin-top:4px; opacity:0.8;">' + (state.currentLang === 'ko' ? '등록된 회원: ' : 'Registered member: ') + umail + '</div>' : '') +
            '</div>';
    }
    const statusHint = payNewMoney > 0 
        ? '<span style="color:var(--accent-gold); font-size:0.75rem;">⏳ Order will be PENDING until Admin confirms external payment.</span>' + corpHint
        : '<span style="color:var(--accent-green); font-size:0.75rem;">✅ Order will be processed automatically.</span>';
    
    let hintEl = document.getElementById('checkout-status-hint');
    if (!hintEl) {
        hintEl = document.createElement('div');
        hintEl.id = 'checkout-status-hint';
        hintEl.style.cssText = 'text-align:center; margin-top:-12px; margin-bottom:12px;';
        const btnRow = document.getElementById('confirm-checkout-btn').parentElement;
        btnRow.parentElement.insertBefore(hintEl, btnRow);
    }
    hintEl.innerHTML = statusHint;
};

window.submitMultiSourceCheckout = async (total) => {
    if (window._actionLock) return;
    window._actionLock = true;

    const btn = document.getElementById('confirm-checkout-btn');
    if (btn) { btn.disabled = true; btn.textContent = '⏳ Processing...'; btn.style.opacity = '0.6'; }

    try {
        const usdtInput = document.getElementById('pay-usdt');
        const payUsdt = usdtInput ? (parseFloat(usdtInput.value) || 0) : 0;
        const payCash = parseFloat(document.getElementById('pay-cash').value) || 0;
        const payNewMoney = Math.max(0, total - payUsdt - payCash);

        const items = state.cart.map(c => ({ product_id: c.product_id, quantity: c.quantity }));
        // Prefer the sending address the member entered at checkout, then the
        // registered sending addresses, then any system-issued wallet address.
        const sendInput = document.getElementById('checkout-send-addr');
        const sendTyped = sendInput ? sendInput.value.trim() : '';
        const sendRegistered = (state.user && (state.user.trc20_address || state.user.bep20_address || '')) || '';
        const sendFallback = (state.user && (state.user.usdt_wallet_address || state.user.usdt_bep20_wallet_address || state.user.usdt_deposit_address || state.user.usdt_bep20_deposit_address || '')) || '';
        const payload = {
            items,
            pay_usdt_wallet: payUsdt,
            pay_cash_wallet: payCash,
            pay_new_money: payNewMoney,
            external_from_address: (payNewMoney > 0 ? (sendTyped || sendRegistered || sendFallback || null) : null)
        };

        const res = await apiCall('/api/orders/checkout', 'POST', payload);
        
        // Clear cart
        state.cart = [];
        saveCart();
        
        // Refresh user data
        state.user = await api.getCurrentUser();
        
        // Remove modal
        const modal = document.getElementById('checkout-modal-wrapper');
        if (modal) modal.remove();
        
        // Show success
        showOrderSuccess(res);
        updateAuthUI();
    } catch (e) {
        showToast(e.message || 'Checkout failed');
        if (btn) { btn.disabled = false; btn.textContent = t('confirmPayment'); btn.style.opacity = '1'; }
    } finally {
        window._actionLock = false;
    }
};

function showOrderSuccess(res) {
    const root = document.getElementById('app-root');
    const isPending = res.status === 'PENDING';
    
    let breakdownHtml = '';
    if ((res.pay_cash_wallet || 0) > 0) {
        breakdownHtml += `<div class="cart-total-row">
            <span class="cart-total-label">💵 ${t('cashWallet')}</span>
            <span class="cart-total-value">$${fmt(res.pay_cash_wallet)} <small style="color:var(--text-secondary);">(+$${fmt(res.fee_cash_wallet)} fee)</small></span>
        </div>`;
    }
    if ((res.pay_usdt_wallet || 0) > 0) {
        breakdownHtml += `<div class="cart-total-row">
            <span class="cart-total-label">💎 ${t('usdtWallet')}</span>
            <span class="cart-total-value">$${fmt(res.pay_usdt_wallet)} <small style="color:var(--text-secondary);">(+$${fmt(res.fee_usdt_wallet)} fee)</small></span>
        </div>`;
    }
    if ((res.pay_new_money || 0) > 0) {
        breakdownHtml += `<div class="cart-total-row">
            <span class="cart-total-label">🏦 ${t('newMoney')}</span>
            <span class="cart-total-value">$${fmt(res.pay_new_money)} <small style="color:var(--text-secondary);">(+$${fmt(res.fee_new_money)} fee)</small></span>
        </div>`;
    }

    root.innerHTML = `<div class="container fade-in">
        <div class="order-success">
            <div class="checkmark">${isPending ? '⏳' : '✓'}</div>
            <h2 style="color:${isPending ? 'var(--accent-gold)' : 'var(--accent-green)'};margin-bottom:8px">${t('orderSuccess')}</h2>
            <p style="color:var(--text-secondary);margin-bottom:24px">${isPending ? t('orderPending') : t('orderAutoProcessed')}</p>
        </div>
        ${isPending && (res.pay_new_money || 0) > 0 ? `
        <div class="card card-glow" style="border:1px solid rgba(240,185,11,0.3); margin-bottom:12px;">
            <div style="font-weight:700; margin-bottom:8px;">🏦 New Money Payment Instructions</div>
            <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.6; margin-bottom:10px;">
                Please send <strong style="color:var(--accent-gold);">$${fmt((res.pay_new_money || 0) + (res.fee_new_money || 0))} USDT</strong> (amount + ${(10).toFixed(0)}% fee) to ONE of the official TeloX corporate wallets below, or pay cash to your Center. Admin will confirm your order once payment is received.
            </p>
            <div style="background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:10px; margin-bottom:8px;">
                <div style="font-size:0.72rem; font-weight:700; color:#c78b4a; margin-bottom:4px;">TRC-20 (Tron)</div>
                <code style="font-size:0.78rem; word-break:break-all; color:var(--text-primary);">TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE</code>
            </div>
            <div style="background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:8px; padding:10px;">
                <div style="font-size:0.72rem; font-weight:700; color:#F0B90B; margin-bottom:4px;">BEP-20 (BSC)</div>
                <code style="font-size:0.78rem; word-break:break-all; color:var(--text-primary);">0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c</code>
            </div>
        </div>` : ''}
        <div class="card card-glow">
            <div class="cart-total-row">
                <span class="cart-total-label">${t('orderTotal')}</span>
                <span class="cart-total-value">$${fmt(res.total_amount)}</span>
            </div>
            <div style="border-top:1px solid var(--border-light); padding-top:10px; margin-top:6px;">
                <div style="font-weight:600; font-size:0.85rem; margin-bottom:6px; color:var(--text-secondary);">${t('feeBreakdown')}:</div>
                ${breakdownHtml}
            </div>
            ${res.new_balance ? `
            <div class="cart-total-row" style="border-top:1px solid var(--border-light);padding-top:10px;margin-top:6px">
                <span class="cart-total-label">${t('cashWallet')}</span>
                <span class="cart-total-value">$${fmt(res.new_balance.cash_wallet)}</span>
            </div>
            <div class="cart-total-row">
                <span class="cart-total-label">Rank</span>
                <span class="rank-badge">${res.new_balance.rank}</span>
            </div>` : ''}
        </div>
        <div style="display:flex;gap:8px;margin-top:16px">
            <button class="btn-primary" style="flex:1;padding:12px" onclick="navigateTo('store')">${t('continueShopping')}</button>
        </div>
    </div>`;
}

