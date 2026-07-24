window.renderUsdtWallet = async function(container) {
    if (!state.user) return;
    const isKo = state.currentLang === 'ko';
    try {
        const info = await api.getUsdtInfo();
        if (!info) return;
        
        const feeInfo = await apiCall('/api/wallet/usdt-withdraw-fee').catch(() => ({ 
            fee_usdt: 5.00, 
            min_withdrawal: 100,
            internal_fee_pct: 8,
            internal_telox_pct: 5,
            internal_center_pct: 3
        }));
        const flatFee = feeInfo.fee_usdt || 5.00;
        const minWithdrawal = feeInfo.min_withdrawal || 100;
        const internalFeePct = feeInfo.internal_fee_pct || 8;
        
        window._usdtFlatFee = flatFee;
        window._usdtMinWithdraw = minWithdrawal;
        window._usdtInternalFeePct = internalFeePct;

        const walletStatus = info.wallet_status || 'none';
        const depositAddress = info.deposit_address;
        const balance = info.balance || 0;
        const txs = info.transactions || [];

        let html = '';

        // Wallet status section
        if (walletStatus === 'none' || walletStatus === 'REJECTED' || walletStatus === 'rejected' || !depositAddress) {
            html += `<div class="card" style="margin-top:20px; border:1px solid rgba(255,183,77,0.3); background:linear-gradient(135deg, rgba(255,183,77,0.05) 0%, rgba(0,0,0,0) 100%);">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
                    <span style="font-size:1.15rem;">🔒</span>
                    <div class="section-title" style="margin:0; flex:1;">${isKo ? 'TeloX USDT 지갑 발급' : 'TeloX USDT Wallet Issuance'}</div>
                    <button class="btn-outline" style="padding:4px 10px; font-size:0.7rem; border:1px solid rgba(255,183,77,0.3); background:rgba(255,183,77,0.08); white-space:nowrap;" onclick="showUsdtWalletGuide()">📖 ${isKo ? '가이드' : 'Guide'}</button>
                </div>
                <p style="color:var(--text-secondary); font-size:0.85rem; margin-bottom:15px; line-height:1.5;">
                    ${isKo 
                        ? '온체인 USDT 거래를 이용하기 위해 TeloX 개인 지갑 주소를 생성할 수 있습니다. <strong>신규 지갑 발급 조건: Current Wallet 잔액 $500 이상 필수</strong>. 조건 충족 시 즉시 자동 발급됩니다.' 
                        : 'You can generate a personal TeloX USDT wallet to make on-chain deposits and withdrawals. <strong>Issuance Requirement: Minimum $500.00 Current Wallet balance</strong>. Issued automatically once requirements are met.'}
                </p>
                <button class="btn-primary" style="width:100%; padding:12px; background:var(--accent-gold); border:none; color:black; font-weight:700; border-radius:6px; cursor:pointer;" onclick="requestWalletFromDashboard()">
                  💳 ${isKo ? 'USDT 지갑 즉시 자동 발급 신청' : 'Request & Issue USDT Wallet'}
                </button>
            </div>`;
        } else {
            // Active wallet section
            html += `
            <div class="card" style="margin-top:20px; border:1px solid rgba(59,130,246,0.3); background:linear-gradient(135deg, rgba(59,130,246,0.05) 0%, rgba(0,0,0,0) 100%);">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
                    <span style="font-size:1.15rem;">📥</span>
                    <div class="section-title" style="margin:0; flex:1;">${isKo ? '개인 TeloX USDT 온체인 입금 주소' : 'Your Personal TeloX USDT Deposit Wallet'}</div>
                    <button class="btn-outline" style="padding:4px 10px; font-size:0.7rem; border:1px solid rgba(59,130,246,0.3); background:rgba(59,130,246,0.08); white-space:nowrap;" onclick="showUsdtWalletGuide()">📖 ${isKo ? '가이드' : 'Guide'}</button>
                </div>
                <div style="display:flex; gap:10px; align-items:center; background:rgba(255,255,255,0.03); padding:10px 12px; border-radius:8px; border:1px solid var(--border-light);">
                    <code style="font-family:monospace; font-size:0.82rem; color:var(--accent-gold); word-break:break-all; flex:1; user-select:all;">${depositAddress}</code>
                    <button class="icon-btn" style="padding:6px 10px; font-size:0.75rem; display:flex; align-items:center; gap:4px; background:var(--bg-tertiary); border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="copyText('${depositAddress}')">
                        📋 <span>${isKo ? '복사' : 'Copy'}</span>
                    </button>
                </div>
                <div style="display:flex; align-items:center; gap:10px; margin-top:10px; flex-wrap:wrap;">
                    <a href="https://tronscan.org/#/address/${depositAddress}" target="_blank" rel="noopener noreferrer" style="display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:6px; border:1px solid rgba(59,130,246,0.3); background:rgba(59,130,246,0.08); color:var(--accent-blue); font-size:0.78rem; font-weight:600; text-decoration:none; transition:all 0.2s;" onmouseover="this.style.background='rgba(59,130,246,0.18)'" onmouseout="this.style.background='rgba(59,130,246,0.08)'">
                        🔍 ${isKo ? 'Tronscan에서 확인' : 'View on Tronscan'}
                    </a>
                    ${state.user.is_admin ? `<button onclick="exportMyPrivateKey()" style="display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:6px; border:1px solid rgba(255,183,77,0.3); background:rgba(255,183,77,0.08); color:var(--accent-gold); font-size:0.78rem; font-weight:600; cursor:pointer; transition:all 0.2s;" onmouseover="this.style.background='rgba(255,183,77,0.18)'" onmouseout="this.style.background='rgba(255,183,77,0.08)'">
                        🔑 ${isKo ? '개인키 복사' : 'Copy Private Key'}
                    </button>` : ''}
                </div>
            </div>

            <div class="card" style="margin-top:16px;">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:12px;">
                    <span style="font-size:1.15rem;">💰</span>
                    <div class="section-title" style="margin:0;">${isKo ? 'USDT 잔액' : 'USDT Balance'}</div>
                </div>
                <div style="font-size:2rem; font-weight:800; color:var(--accent-green); margin:10px 0;">
                    ${balance.toFixed(2)} USDT
                </div>
            </div>

            <!-- Transfer Tabs -->
            <div class="card" style="margin-top:16px; padding: 12px 16px;">
                <div style="display:flex; border-bottom:1px solid var(--border-light); margin-bottom:15px; gap:10px;">
                    <button id="tab-btn-external" style="flex:1; padding:10px; background:rgba(59,130,246,0.1); border:none; border-bottom:2px solid var(--accent-blue); color:white; font-weight:700; cursor:pointer;" onclick="switchUsdtTab('external')">
                        ${isKo ? '외부 지갑 출금' : 'External Wallet Withdraw'}
                    </button>
                    <button id="tab-btn-internal" style="flex:1; padding:10px; background:transparent; border:none; border-bottom:2px solid transparent; color:var(--text-secondary); font-weight:600; cursor:pointer;" onclick="switchUsdtTab('internal')">
                        ${isKo ? 'TeloX 회원간 송금' : 'TeloX Member Transfer'}
                    </button>
                </div>

                <!-- Tab 1: External Withdrawal -->
                <div id="usdt-tab-external">
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:12px; line-height:1.4;">
                        ${isKo 
                            ? `외부 거래소/개인 지갑으로 USDT(TRC20)를 전송합니다.<br>
                               수수료 규정: <strong style="color:var(--accent-gold);">최초 외부 출금 $5.00 flat fee, 이후 $3.00 flat fee</strong><br>
                               최소 출금 금액: <strong>100.00 USDT</strong>`
                            : `Transfer USDT (TRC-20) to any external exchange or private wallet.<br>
                               Fee Schedule: <strong style="color:var(--accent-gold);">$5.00 flat fee for first transfer, $3.00 flat fee thereafter</strong><br>
                               Minimum amount: <strong>100.00 USDT</strong>`}
                    </div>
                    <div style="margin-bottom:10px;">
                        <input type="number" id="usdt-withdraw-amount" placeholder="${isKo ? '최소 100 USDT' : 'Min 100 USDT'}" min="100" step="0.01" style="width:100%; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.95rem; box-sizing:border-box;">
                    </div>
                    <div style="margin-bottom:15px;">
                        <input type="text" id="usdt-withdraw-address" placeholder="${isKo ? '출금 받을 USDT TRC20 주소 (T로 시작)' : 'Recipient TRC20 address (Starts with T)'}" style="width:100%; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.95rem; box-sizing:border-box;">
                    </div>
                    <button class="btn-primary" style="width:100%; padding:12px; font-weight:700;" onclick="submitUsdtWithdraw()">${isKo ? '외부 출금 실행' : 'Execute External Withdrawal'}</button>
                </div>

                <!-- Tab 2: Internal Payout -->
                <div id="usdt-tab-internal" style="display:none;">
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:12px; line-height:1.4;">
                        ${isKo 
                            ? `다른 TeloX 회원의 USDT 온체인 지갑 주소로 즉시 전송합니다.<br>
                               수수료 규정: <strong>총 8%</strong> (TeloX 5%, Center Head 3% 포함)<br>
                               최소 전송 금액: <strong>100.00 USDT</strong>`
                            : `Transfer USDT instantly to another TeloX member's on-chain wallet.<br>
                               Fee Schedule: <strong>Total 8% Fee</strong> (5% TeloX, 3% Center Head)<br>
                               Minimum amount: <strong>100.00 USDT</strong>`}
                    </div>
                    <div style="margin-bottom:10px;">
                        <input type="number" id="usdt-internal-amount" placeholder="${isKo ? '최소 100 USDT' : 'Min 100 USDT'}" min="100" step="0.01" style="width:100%; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.95rem; box-sizing:border-box;">
                    </div>
                    <div style="margin-bottom:15px;">
                        <input type="text" id="usdt-internal-recipient" placeholder="${isKo ? '수신인 이메일, TeloX ID 또는 사용자명' : 'Recipient Email, TeloX ID or Username'}" style="width:100%; padding:12px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.95rem; box-sizing:border-box;">
                    </div>
                    <button class="btn-primary" style="width:100%; padding:12px; background:var(--accent-green); color:white; font-weight:700; border:none;" onclick="submitUsdtInternalPayout()">${isKo ? '회원 송금 실행' : 'Execute Member Payout'}</button>
                </div>
                
                <div id="usdt-withdraw-result" style="margin-top:10px; font-size:0.8rem; text-align:center;"></div>
            </div>`;

            // Transaction history
            if (txs.length > 0) {
                html += `<div class="card" style="margin-top:16px;">
                    <div class="section-title">${isKo ? 'USDT 거래 내역' : 'USDT Transaction History'}</div>
                    <div style="margin-top:10px;">`;
                txs.forEach(tx => {
                    const isDeposit = tx.tx_type === 'deposit' || tx.tx_type === 'internal_receive';
                    const color = isDeposit ? 'var(--accent-green)' : tx.status === 'pending' ? 'var(--accent-gold)' : 'var(--accent-red)';
                    const sign = isDeposit ? '+' : '-';
                    
                    let typeText = tx.tx_type;
                    if (tx.tx_type === 'deposit') typeText = isKo ? '온체인 입금' : 'On-Chain Deposit';
                    else if (tx.tx_type === 'withdrawal') typeText = isKo ? '외부 출금' : 'External Withdrawal';
                    else if (tx.tx_type === 'internal_payout') typeText = isKo ? '내부 송금(보냄)' : 'Internal Payout (Sent)';
                    else if (tx.tx_type === 'internal_receive') typeText = isKo ? '내부 송금(받음)' : 'Internal Payout (Received)';
                    else if (tx.tx_type === 'payout') typeText = isKo ? '회사 정산 Payout' : 'Corporate Payout';

                    html += `<div style="display:flex; justify-content:space-between; align-items:center; padding:8px 0; border-bottom:1px solid var(--border-light); font-size:0.78rem;">
                        <div>
                            <div style="font-weight:600;">${typeText}</div>
                            <div style="color:var(--text-secondary); font-size:0.7rem;">${tx.created_at ? new Date(tx.created_at).toLocaleString() : ''}</div>
                            ${tx.tx_hash && tx.tx_hash !== 'manual_override' && tx.tx_hash !== 'manual' && tx.tx_hash !== 'pending_trx' ? `<a href="https://tronscan.org/#/transaction/${tx.tx_hash}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-size:0.65rem; word-break:break-all; text-decoration:none; display:block;" onmouseover="this.style.textDecoration='underline'" onmouseout="this.style.textDecoration='none'">${tx.tx_hash.slice(0, 20)}... 🔗</a>` : ''}
                            <div style="color:var(--text-secondary); font-size:0.68rem; font-style:italic;">${tx.description || ''}</div>
                        </div>
                        <div style="text-align:right;">
                            <div style="color:${color}; font-weight:700;">${sign}${tx.amount.toFixed(2)} USDT</div>
                            ${tx.fee > 0 ? `<div style="font-size:0.65rem; color:var(--text-secondary);">${isKo ? '수수료' : 'Fee'}: ${tx.fee.toFixed(2)} USDT</div>` : ''}
                            <div style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; font-weight:700;">${tx.status}</div>
                        </div>
                    </div>`;
                });
                html += `</div></div>`;
            }
        }

        // Find insertion point after the payout section
        const payoutContainer = container.querySelector('#payout-requests-container');
        if (payoutContainer && payoutContainer.parentNode) {
            const usdtDiv = document.createElement('div');
            usdtDiv.id = 'usdt-wallet-root-container';
            usdtDiv.innerHTML = html;
            payoutContainer.parentNode.insertBefore(usdtDiv, payoutContainer.nextSibling);
        } else {
            container.insertAdjacentHTML('beforeend', html);
        }
    } catch (e) {
        console.error('USDT wallet render error:', e);
    }
};

window.switchUsdtTab = function(tab) {
    const extTab = document.getElementById('usdt-tab-external');
    const intTab = document.getElementById('usdt-tab-internal');
    const extBtn = document.getElementById('tab-btn-external');
    const intBtn = document.getElementById('tab-btn-internal');
    
    if (tab === 'external') {
        extTab.style.display = 'block';
        intTab.style.display = 'none';
        
        extBtn.style.background = 'rgba(59,130,246,0.1)';
        extBtn.style.borderBottom = '2px solid var(--accent-blue)';
        extBtn.style.color = 'white';
        extBtn.style.fontWeight = '700';

        intBtn.style.background = 'transparent';
        intBtn.style.borderBottom = '2px solid transparent';
        intBtn.style.color = 'var(--text-secondary)';
        intBtn.style.fontWeight = '600';
    } else {
        extTab.style.display = 'none';
        intTab.style.display = 'block';

        extBtn.style.background = 'transparent';
        extBtn.style.borderBottom = '2px solid transparent';
        extBtn.style.color = 'var(--text-secondary)';
        extBtn.style.fontWeight = '600';

        intBtn.style.background = 'rgba(34,197,94,0.1)';
        intBtn.style.borderBottom = '2px solid var(--accent-green)';
        intBtn.style.color = 'white';
        intBtn.style.fontWeight = '700';
    }
    const resultDiv = document.getElementById('usdt-withdraw-result');
    if (resultDiv) resultDiv.innerHTML = '';
};

window.submitUsdtWithdraw = async function() {
    const isKo = state.currentLang === 'ko';
    const amount = parseFloat(document.getElementById('usdt-withdraw-amount')?.value);
    const toAddress = document.getElementById('usdt-withdraw-address')?.value?.trim();
    const resultDiv = document.getElementById('usdt-withdraw-result');
    if (!resultDiv) return;
    
    if (!amount || amount <= 0) {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '올바른 금액을 입력해주세요.' : 'Please enter a valid amount.'}</span>`;
        return;
    }
    if (amount < 100) {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '최소 출금 금액은 100 USDT 입니다.' : 'Minimum withdrawal is 100 USDT.'}</span>`;
        return;
    }
    if (!toAddress || toAddress.length !== 34 || toAddress[0] !== 'T') {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '올바른 TRC-20 주소를 입력해주세요.' : 'Please enter a valid TRC-20 address.'}</span>`;
        return;
    }

    const flatFee = window._usdtFlatFee || 5.00;
    const totalDeduction = amount + flatFee;

    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:460px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative; max-height:85vh; overflow-y:auto;">
                <h2 style="color:var(--accent-blue); margin-bottom:15px; font-size:1.3rem;">💸 ${isKo ? '외부 USDT 출금 확인' : 'Confirm External USDT Withdrawal'}</h2>

                <div style="text-align:left; background:rgba(255,255,255,0.02); padding:15px; border-radius:8px; border:1px solid var(--border-light); font-size:0.85rem; line-height:1.6; margin-bottom:15px; color:var(--text-primary);">
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                        <span>${isKo ? '출금 신청 금액:' : 'Withdrawal Amount:'}</span>
                        <span style="font-weight:700; color:white;">${amount.toFixed(2)} USDT</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid var(--border-light);">
                        <span>${isKo ? '고정 가스 및 대기 수수료:' : 'Flat Network & Gas Fee:'}</span>
                        <span style="font-weight:700; color:var(--accent-gold);">${flatFee.toFixed(2)} USDT</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-weight:700; font-size:0.95rem; margin-top:6px;">
                        <span>${isKo ? '총 차감 예정 금액:' : 'Total Deducted:'}</span>
                        <span style="color:var(--accent-red);">${totalDeduction.toFixed(2)} USDT</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-top:6px;">
                        <span>${isKo ? '최종 전송(수령) 금액:' : 'Net Transferred Amount:'}</span>
                        <span style="font-weight:700; color:var(--accent-green);">${amount.toFixed(2)} USDT</span>
                    </div>
                    <div style="font-size:0.72rem; color:var(--text-secondary); margin-top:10px; line-height:1.4; word-break:break-all;">
                        📍 ${isKo ? '수신 지갑 주소:' : 'Destination Wallet:'} <span style="color:var(--accent-gold); font-family:monospace;">${toAddress}</span>
                    </div>
                </div>

                <div style="text-align:left; background:rgba(255,215,0,0.03); padding:12px; border-radius:8px; border:1px solid rgba(255,215,0,0.15); margin-bottom:15px; font-size:0.72rem; line-height:1.6; color:var(--text-secondary);">
                    <div style="font-weight:700; color:var(--accent-gold); margin-bottom:6px; font-size:0.78rem;">
                        ${isKo ? '📋 출금 주의사항' : '📋 Withdrawal Terms'}
                    </div>
                    <ul style="margin:0; padding-left:16px;">
                        <li>${isKo 
                            ? '신청 완료 즉시 싱가포르 보안 서버 게이트웨이를 통해 온체인 전송이 자동으로 실시간 시작됩니다.' 
                            : 'On-chain transfer starts automatically and instantly via the Singapore gateway.'}</li>
                        <li>${isKo 
                            ? '블록체인 전송 완료 후에는 취소 또는 변경이 절대 불가하오니 수신 주소를 다시 한 번 확인해주세요.' 
                            : 'Once executed, blockchain transfers are irreversible. Please ensure the target address is correct.'}</li>
                    </ul>
                </div>

                <div style="text-align:left; margin-bottom:18px;">
                    <label style="display:flex; align-items:flex-start; gap:10px; cursor:pointer; user-select:none;">
                        <input type="checkbox" id="usdt-withdraw-agree" onchange="document.getElementById('btn-withdraw-confirm-user').disabled = !this.checked; document.getElementById('btn-withdraw-confirm-user').style.opacity = this.checked ? '1' : '0.4';" style="width:18px; height:18px; min-width:18px; accent-color:var(--accent-gold); cursor:pointer; margin-top:2px;">
                        <span style="font-size:0.75rem; line-height:1.5; color:var(--text-primary);">
                            ${isKo 
                                ? '본인은 위 수령 주소가 올바름을 확인하였으며, 출금에 따른 수수료 차감 및 취소 불가 정책에 동의합니다.'
                                : 'I verify that the destination wallet address is correct and I agree to the fee schedule and irreversible transaction policy.'}
                        </span>
                    </label>
                </div>

                <div style="display:flex; gap:12px; justify-content:center;">
                    <button id="btn-withdraw-confirm-user" disabled class="btn-primary" style="flex:1; padding:12px; background:var(--accent-blue); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer; opacity:0.4; transition:opacity 0.2s;">${isKo ? '동의 및 출금 실행' : 'Agree & Execute'}</button>
                    <button class="btn-secondary" style="flex:1; padding:12px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');

    document.getElementById('btn-withdraw-confirm-user').onclick = async () => {
        const contentDiv = m.querySelector('.modal-content');
        contentDiv.innerHTML = `
            <h2 style="color:var(--accent-gold); margin-bottom:20px; font-size:1.4rem;">⚡ ${isKo ? '출금 처리 중' : 'Processing Withdrawal...'}</h2>
            <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:30px 0;">
                <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin-bottom:15px;"></div>
            </div>
        `;
        try {
            const res = await api.usdtWithdraw(amount, toAddress);
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.4rem;">✅ ${isKo ? '출금 완료' : 'Withdrawal Completed'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px;">
                    ${isKo ? '출금이 성공적으로 실행되었습니다!' : 'Withdrawal executed successfully!'}
                </p>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal(); state.lastRenderedView = null; renderView('wallet');">${isKo ? '확인' : 'Got it'}</button>
            `;
        } catch (e) {
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.4rem;">❌ ${isKo ? '출금 실패' : 'Withdrawal Failed'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:20px;">
                    <span style="color:var(--accent-red); font-weight:bold;">${e.message}</span>
                </p>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '확인' : 'Got it'}</button>
            `;
        }
    };
};

window.submitUsdtInternalPayout = async function() {
    const isKo = state.currentLang === 'ko';
    const amount = parseFloat(document.getElementById('usdt-internal-amount')?.value);
    const recipient = document.getElementById('usdt-internal-recipient')?.value?.trim();
    const resultDiv = document.getElementById('usdt-withdraw-result');
    if (!resultDiv) return;
    
    if (!amount || amount <= 0) {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '올바른 금액을 입력해주세요.' : 'Please enter a valid amount.'}</span>`;
        return;
    }
    if (amount < 100) {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '최소 전송 금액은 100 USDT 입니다.' : 'Minimum transfer is 100 USDT.'}</span>`;
        return;
    }
    if (!recipient) {
        resultDiv.innerHTML = `<span style="color:var(--accent-red);">${isKo ? '수신 회원 정보를 입력해주세요.' : 'Please enter recipient details.'}</span>`;
        return;
    }

    const feePct = window._usdtInternalFeePct || 8;
    const feeAmount = amount * (feePct / 100);
    const totalDeduction = amount + feeAmount;

    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:460px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative; max-height:85vh; overflow-y:auto;">
                <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.3rem;">💸 ${isKo ? '회원간 USDT 송금 확인' : 'Confirm Member USDT Transfer'}</h2>

                <div style="text-align:left; background:rgba(255,255,255,0.02); padding:15px; border-radius:8px; border:1px solid var(--border-light); font-size:0.85rem; line-height:1.6; margin-bottom:15px; color:var(--text-primary);">
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                        <span>${isKo ? '송금 예정 금액:' : 'Transfer Amount:'}</span>
                        <span style="font-weight:700; color:white;">${amount.toFixed(2)} USDT</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid var(--border-light);">
                        <span>${isKo ? `송금 수수료 (${feePct}%):` : `Transfer Fee (${feePct}%):`}</span>
                        <span style="font-weight:700; color:var(--accent-gold);">${feeAmount.toFixed(2)} USDT</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-weight:700; font-size:0.95rem; margin-top:6px;">
                        <span>${isKo ? '총 차감 예정 금액:' : 'Total Deducted:'}</span>
                        <span style="color:var(--accent-red);">${totalDeduction.toFixed(2)} USDT</span>
                    </div>
                    <div style="font-size:0.72rem; color:var(--text-secondary); margin-top:10px; line-height:1.4;">
                        👤 ${isKo ? '수신 회원:' : 'Recipient:'} <strong style="color:var(--accent-gold);">${recipient}</strong>
                    </div>
                </div>

                <div style="text-align:left; background:rgba(255,215,0,0.03); padding:12px; border-radius:8px; border:1px solid rgba(255,215,0,0.15); margin-bottom:15px; font-size:0.72rem; line-height:1.6; color:var(--text-secondary);">
                    <div style="font-weight:700; color:var(--accent-gold); margin-bottom:6px; font-size:0.78rem;">
                        ${isKo ? '📋 송금 안내 사항' : '📋 Transfer Details'}
                    </div>
                    <ul style="margin:0; padding-left:16px;">
                        <li>${isKo 
                            ? `수수료는 TeloX 5%, 센터장 피드백 3%를 합산한 총 8%가 적용됩니다.` 
                            : `The fee consists of 5% TeloX and 3% Center Head (total 8%).`}</li>
                        <li>${isKo 
                            ? '송금은 완료되는 즉시 취소가 불가능하므로 수신인의 정보를 반드시 확인해주시기 바랍니다.' 
                            : 'Internal transfers are credited instantly and cannot be reversed. Please verify recipient details.'}</li>
                    </ul>
                </div>

                <div style="display:flex; gap:12px; justify-content:center;">
                    <button id="btn-internal-confirm-user" class="btn-primary" style="flex:1; padding:12px; background:var(--accent-green); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;">${isKo ? '송금 실행' : 'Execute Transfer'}</button>
                    <button class="btn-secondary" style="flex:1; padding:12px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');

    document.getElementById('btn-internal-confirm-user').onclick = async () => {
        const contentDiv = m.querySelector('.modal-content');
        contentDiv.innerHTML = `
            <h2 style="color:var(--accent-gold); margin-bottom:20px; font-size:1.4rem;">⚡ ${isKo ? '송금 처리 중' : 'Processing Transfer...'}</h2>
            <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:30px 0;">
                <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin-bottom:15px;"></div>
            </div>
        `;
        try {
            const res = await api.usdtInternalPayout(amount, recipient);
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.4rem;">✅ ${isKo ? '송금 완료' : 'Transfer Completed'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px;">
                    ${res.message}
                </p>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal(); state.lastRenderedView = null; renderView('wallet');">${isKo ? '확인' : 'Got it'}</button>
            `;
        } catch (e) {
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.4rem;">❌ ${isKo ? '송금 실패' : 'Transfer Failed'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:20px;">
                    <span style="color:var(--accent-red); font-weight:bold;">${e.message}</span>
                </p>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '확인' : 'Got it'}</button>
            `;
        }
    };
};

window.requestWalletFromDashboard = async function() {
    const isKo = state.currentLang === 'ko';
    try {
        await apiCall('/api/profile/request-wallet-address', 'POST');
        showToast(isKo ? '지갑이 자동으로 발급 및 활성화되었습니다!' : 'USDT Wallet has been automatically issued and activated!');
        state.lastRenderedView = null;
        await renderView('wallet');
    } catch (e) {
        showToast(e.message);
    }
};

window.showUsdtWalletGuide = function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:550px; padding:25px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:left; position:relative; max-height:85vh; overflow-y:auto; line-height:1.6; font-size:0.88rem; color:var(--text-primary);">
                <h2 style="color:var(--accent-blue); margin-bottom:15px; font-size:1.3rem; border-bottom:1px solid var(--border-light); padding-bottom:8px;">📖 ${isKo ? 'USDT 지갑 가이드' : 'USDT Wallet Guide'}</h2>
                
                <h4 style="color:var(--accent-gold); margin:12px 0 6px 0;">1. ${isKo ? '자동 입금 충전' : 'Automated Deposits'}</h4>
                <p style="margin:0 0 10px 0;">${isKo ? '회원의 개인 TeloX USDT TRC20 지갑 주소로 USDT를 전송하시면, 블록체인 트랜잭션이 확인된 후 TeloX USDT 잔액에 5분 내로 자동 충전됩니다.' : 'Send USDT TRC-20 to your personal TeloX address; it will credit automatically within 5 minutes of confirmation.'}</p>
                
                <h4 style="color:var(--accent-gold); margin:12px 0 6px 0;">2. ${isKo ? '외부 출금 규정' : 'External Withdrawal Rules'}</h4>
                <p style="margin:0 0 10px 0;">${isKo ? '개인 외부 거래소(바이낸스, 업비트 등) 또는 개인 지갑으로 출금합니다. 최소 출금 금액은 100 USDT이며, 수수료는 최초 1회 $5.00 플랫피, 2회차 이후부터는 $3.00 플랫피가 부과됩니다.' : 'Withdraw to external addresses. Minimum amount is 100 USDT. Fee is $5 flat for the first withdrawal, and $3 flat for subsequent withdrawals.'}</p>
                
                <h4 style="color:var(--accent-gold); margin:12px 0 6px 0;">3. ${isKo ? 'TeloX 회원간 송금' : 'TeloX Member Transfer'}</h4>
                <p style="margin:0 0 10px 0;">${isKo ? '다른 TeloX 회원의 개인 지갑으로 즉시 USDT를 송금할 수 있습니다. 수수료는 총 8% (TeloX 5%, 추천 센터장 3%)가 합산되어 차감됩니다.' : 'Transfer to another TeloX member. Total fee is 8% (5% TeloX, 3% Center Head).'}</p>
                
                <button class="btn-primary" style="width:100%; padding:10px; margin-top:20px; font-weight:700;" onclick="closeModal()">${isKo ? '닫기' : 'Close'}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
};

window.exportMyPrivateKey = async function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:500px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid rgba(255,183,77,0.3); text-align:center;">
                <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin:20px auto;"></div>
                <div style="color:var(--text-secondary); font-size:0.85rem;">${isKo ? '개인키를 복호화하고 있습니다...' : 'Decrypting your private key...'}</div>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
    try {
        const data = await apiCall('/api/wallet/export-private-key');
        const contentDiv = m.querySelector('.modal-content');
        contentDiv.innerHTML = `
            <h2 style="color:var(--accent-gold); margin-bottom:10px; font-size:1.2rem;">🔑 ${isKo ? '개인키 내보내기' : 'Export Private Key'}</h2>
            <div style="background:rgba(255,0,0,0.08); border:1px solid rgba(255,0,0,0.2); border-radius:8px; padding:12px; margin-bottom:15px; font-size:0.78rem; line-height:1.5; color:var(--accent-red); text-align:left;">
                ⚠️ ${isKo ? '이 키는 절대 타인에게 공유하지 마세요. 이 키를 가진 사람은 귀하의 자금을 모두 가져갈 수 있습니다.' : 'NEVER share this key with anyone. Anyone with this key can steal ALL your funds.'}
            </div>
            <div style="text-align:left; margin-bottom:15px;">
                <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '지갑 주소' : 'Wallet Address'}:</div>
                <code style="font-family:monospace; font-size:0.78rem; color:var(--accent-gold); word-break:break-all; display:block; padding:8px; background:rgba(255,255,255,0.03); border-radius:6px; border:1px solid var(--border-light);">${data.address}</code>
            </div>
            <div style="text-align:left; margin-bottom:15px;">
                <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">Private Key (Hex):</div>
                <div style="position:relative;">
                    <code id="exported-priv-key" style="font-family:monospace; font-size:0.72rem; color:var(--accent-red); word-break:break-all; display:block; padding:10px; background:rgba(255,0,0,0.05); border-radius:6px; border:1px solid rgba(255,0,0,0.2); user-select:all;">${data.private_key_hex}</code>
                </div>
            </div>
            <div style="display:flex; gap:10px;">
                <button class="btn-primary" style="flex:1; padding:12px; background:var(--accent-gold); color:black; font-weight:700; border:none; border-radius:6px; cursor:pointer;" onclick="
                    navigator.clipboard.writeText(document.getElementById('exported-priv-key').textContent).then(function() {
                        const btn = document.getElementById('copy-pk-btn');
                        btn.textContent = '${isKo ? '복사됨!' : 'Copied!'}';
                        btn.style.background = 'var(--accent-green)';
                        btn.style.color = 'white';
                    });
                " id="copy-pk-btn">📋 ${isKo ? '개인키 복사' : 'Copy Private Key'}</button>
                <button class="btn-secondary" style="flex:1; padding:12px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '닫기' : 'Close'}</button>
            </div>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        `;
    } catch (e) {
        const contentDiv = m.querySelector('.modal-content');
        contentDiv.innerHTML = `
            <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.2rem;">❌ ${isKo ? '개인키 내보내기 실패' : 'Export Failed'}</h2>
            <p style="font-size:0.85rem; color:var(--text-primary); margin-bottom:20px;">
                <span style="color:var(--accent-red); font-weight:bold;">${e.message}</span>
            </p>
            <button class="btn-primary" style="width:100%; padding:12px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '확인' : 'Got it'}</button>
        `;
    }
};
