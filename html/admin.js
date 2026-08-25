window.renderAdmin = async (c) => {
    if (!isAdmin(state.user)) {
        c.innerHTML = '<div class="card" style="text-align:center">Unauthorized</div>';
        return;
    }
    const isKo = state.currentLang === 'ko';
    const _a = (s) => isKo ? s[0] : s[1];

    // Render skeleton immediately — no API blocking
    c.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; flex-wrap:wrap; gap:10px;">
            <div class="view-title" style="margin-bottom:0;">${_a(['관리자 대시보드', 'Admin Dashboard'])}</div>
        </div>

        <div id="admin-action-required"></div>

        <div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:20px;">
            <button onclick="showAdminList('coin_airdrop')" class="btn-primary" style="padding:12px 20px; background:linear-gradient(90deg,var(--accent-gold),#ffaa00); color:#000; font-weight:800; font-size:0.85rem; border:none; border-radius:8px; cursor:pointer; box-shadow:0 4px 15px rgba(255,165,0,0.3);">${_a(['🪙 코인 에어드랍 이벤트', '🪙 Coin Airdrop Event'])}</button>
        </div>

        <div class="balance-grid" style="margin-bottom:20px;">
            <div class="balance-card">
                <div class="balance-label">${_a(['👥 총 회원수', '👥 Total Members'])}</div>
                <div class="balance-value" id="adm-total-users">...</div>
            </div>
            <div class="balance-card">
                <div class="balance-label">${_a(['📦 총 주문수', '📦 Total Orders'])}</div>
                <div class="balance-value" id="adm-total-orders">...</div>
            </div>
            <div class="balance-card" onclick="showDailySalesModal()" style="cursor:pointer; position:relative; overflow:hidden;">
                <div class="balance-label">${_a(['💰 총 매출액', '💰 Total Sales'])}</div>
                <div class="balance-value" style="color:var(--accent-gold)" id="adm-total-sales">...</div>
                <div style="font-size:0.55rem; color:var(--text-secondary); margin-top:2px;">📈 ${_a(['클릭하여 추이 보기', 'Click to view trends'])}</div>
            </div>
            <div class="balance-card" style="border:1px solid rgba(76,175,80,0.3); background:linear-gradient(135deg, rgba(76,175,80,0.08) 0%, rgba(0,0,0,0) 100%);">
                <div class="balance-label">${_a(['📊 금일 총 배당액', '📊 Today Total Dividend'])}</div>
                <div class="balance-value" style="color:var(--accent-green); font-size:1.3rem; font-weight:800;" id="adm-today-dividend">...</div>
                <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px; line-height:1.4;" id="adm-today-breakdown"></div>
            </div>
            </div>

        <div class="card" style="margin:0 0 20px 0;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px;">
                <div class="section-title" style="margin:0;">${_a(['💰 매출 및 재무 원장', '💰 Sales & Financial Ledger'])}</div>
                <div style="font-size:1.2rem; font-weight:800; color:var(--accent-gold);" id="adm-ledger-sales">...</div>
            </div>
            <div style="display:grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap:12px;">
                <button class="btn-primary" id="adm-orders-btn" style="display:flex; align-items:center; justify-content:center; gap:8px;" onclick="showAdminList('sales')">
                    <span>${_a(['주문 관리', 'Manage Orders'])}</span>
                </button>
                <button class="btn-secondary" onclick="showAdminList('all_transactions')">${_a(['전체 거래 내역', 'All Transactions'])}</button>
                <button class="btn-secondary" onclick="showAdminList('dividends')">${_a(['수당 원장', 'Incentives Ledger'])}</button>
                <button class="btn-secondary" id="adm-payout-btn" style="border:1px solid rgba(0,163,255,0.3); background:rgba(0,163,255,0.05); font-weight:700; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="showAdminList('payout_requests')">
                    <span>💳 ${_a(['출금 관리', 'Payout Management'])}</span>
                </button>
                <button class="btn-secondary" onclick="showAdminList('coin_airdrop')">${_a(['코인 에어드랍 저널', 'Coin Airdrop Journal'])}</button>
                <button class="btn-secondary" style="border:1px solid rgba(255,215,0,0.3); background:rgba(255,215,0,0.05); font-weight:700;" onclick="showAdminAccountingReports()">📊 ${_a(['회계 보고서', 'Accounting Reports'])}</button>
                <button class="btn-secondary" style="border:1px solid rgba(212,175,55,0.35); background:rgba(212,175,55,0.06); font-weight:700; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="showAdminList('suppliers')">
                    <span>🚚 ${_a(['공급망 (공급사 25%)', 'Supply Chain (25%)'])}</span>
                </button>
            </div>
        </div>

        <div class="card" style="margin:0 0 20px 0;">
            <div class="section-title">${_a(['👥 회원 관리', '👥 Members'])}</div>
            <div style="display:flex; flex-direction:column; gap:10px; margin-top:15px;">
                <div style="display:flex; gap:10px;">
                    <button class="btn-primary" id="adm-members-btn" style="flex:1; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="showAdminList('users')">
                        <span>${_a(['회원 목록 관리', 'Managing Members'])}</span>
                    </button>
                    <button class="btn-outline" style="flex:1" onclick="showAdminNetworkTree()">${_a(['네트워크 트리 뷰', 'Network Tree View'])}</button>
                </div>
                <button class="btn-secondary" style="width:100%; border:1px solid rgba(0,163,255,0.3); background:rgba(0,163,255,0.05); color:white; padding:10px;" onclick="showAdminList('top_tiers')">🏢 ${_a(['지사 및 센터 관리', 'Branches & Centers Management'])}</button>
                <button class="btn-secondary" style="width:100%; border:1px solid rgba(255,193,7,0.3); background:rgba(255,193,7,0.05); color:white; padding:10px;" onclick="showAdminList('high_rankers')">👑 ${_a(['우수 직급자 관리', 'High Ranker Management'])}</button>
                <button class="btn-secondary" id="adm-email-btn" style="width:100%; border:1px solid rgba(212,175,55,0.3); background:rgba(212,175,55,0.05); color:white; padding:10px; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="showAdminList('email_requests')">
                    📧 ${_a(['@teloxlife.com 이메일 관리', '@teloxlife.com Email Management'])}
                </button>
            </div>
        </div>



        <div class="balance-card" onclick="showAdminList('usdt_transactions')" style="cursor:pointer; border:1px solid rgba(212,175,55,0.35); background:linear-gradient(135deg, rgba(212,175,55,0.08) 0%, rgba(0,0,0,0) 100%); width:100%; position:relative; margin-bottom:20px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap;">
                <div class="balance-label">${_a(['🏢 회사 USDT 총 잔액', '🏢 Corporate USDT Total'])}</div>
                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap; justify-content:flex-end;">
                    <span id="gas-status-mini" style="cursor:pointer; white-space:nowrap;" onclick="event.stopPropagation(); showGasWarningModal()"></span>
                    <button class="btn-outline" style="padding:3px 8px; font-size:0.62rem; border-radius:4px; cursor:pointer; white-space:nowrap; border-color:rgba(212,175,55,0.3);" onclick="event.stopPropagation(); if(window.refreshCorporateBalances) { this.disabled = true; const t = this; t.innerHTML = '⏳ ...'; window.refreshCorporateBalances().finally(() => { t.disabled = false; t.innerHTML = '🔄 ' + ('${isKo}' === 'true' ? '갱신' : 'Refresh'); }); }">🔄 ${isKo ? '갱신' : 'Refresh'}</button>
                    <button class="btn-primary" style="padding:3px 10px; font-size:0.62rem; background:linear-gradient(90deg,#ffaa00,#f59e0b); color:#000; font-weight:800; border:none; border-radius:4px; cursor:pointer; white-space:nowrap; box-shadow:0 2px 6px rgba(255,165,0,0.35);" onclick="event.stopPropagation(); showAdminList('usdt_transactions')">💳 ${_a(['발급 요청', 'Issuance Requests'])}</button>
                    <button class="btn-primary" style="padding:3px 10px; font-size:0.62rem; background:linear-gradient(90deg,#ffaa00,#f59e0b); color:#000; font-weight:800; border:none; border-radius:4px; cursor:pointer; white-space:nowrap; box-shadow:0 2px 6px rgba(255,165,0,0.35);" onclick="event.stopPropagation(); adminSweepAll()">🧹 Sweep</button>
                </div>
            </div>
            <div class="balance-value" style="color:var(--text-primary); font-size:1.15rem; font-weight:800;" id="corporate-usdt-total-val">-- USDT</div>
            <div style="display:flex; gap:16px; margin-top:8px; flex-wrap:wrap; font-size:0.82rem;">
                <span style="font-weight:700; color:#c78b4a;">🟫 ${_a(['TRC-20', 'TRC-20'])} (${_a(['입금', 'RECEIVE'])}): $<span id="corp-trc-usdt-val">--</span></span>
                <span style="font-weight:700; color:#F0B90B;">🟨 ${_a(['BEP-20', 'BEP-20'])} (${_a(['입금', 'RECEIVE'])}): $<span id="corp-bep-usdt-val">--</span></span>
            </div>
            <div style="display:flex; gap:16px; margin-top:4px; flex-wrap:wrap; font-size:0.75rem; font-weight:700;">
                <span style="color:#c78b4a;">${_a(['즉시송금', 'SEND'])} (TRC-20): $<span id="corp-trc-send-val" style="color:#c78b4a;">--</span></span>
                <span style="color:#F0B90B;">${_a(['즉시송금', 'SEND'])} (BEP-20): $<span id="corp-bep-send-val" style="color:#F0B90B;">--</span></span>
            </div>
            <div style="display:flex; gap:10px; margin-top:6px; align-items:center; flex-wrap:wrap; font-size:0.75rem; font-weight:700;">
                <span style="color:var(--text-secondary); cursor:pointer;" id="corp-trx-mini" onclick="event.stopPropagation(); showGasWarningModal()">⛽ TRX: --</span>
                <span style="color:var(--text-secondary); cursor:pointer;" id="corp-bnb-mini" onclick="event.stopPropagation(); showGasWarningModal()">⛽ BNB: --</span>
                <span style="font-size:0.6rem; color:var(--text-secondary); font-weight:400;" id="corporate-balance-updated"></span>
            </div>
            <div id="corp-wallets-table" style="margin-top:10px;"></div>
        </div>

        <div style="margin-bottom:10px; font-weight:700; font-size:0.85rem; color:var(--text-secondary); margin-top:10px;">
            ${_a(['📊 플랫폼 재정 현황 및 수수료 수입', '📊 Platform Liabilities & Fee Earnings'])}
        </div>
        <div class="balance-grid" style="margin-bottom:20px; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));">
            <div class="balance-card" style="border:1px solid rgba(255,255,255,0.1); background:rgba(255,255,255,0.02);">
                <div class="balance-label">${_a(['💸 회원 총 Cash 잔액 (지급 대기)', '💸 Members Total Cash (Potential Payouts)'])}</div>
                <div class="balance-value" style="font-size:1.2rem; font-weight:800; color:var(--text-primary);" id="total-member-cash-val">...</div>
            </div>
            <div class="balance-card" style="border:1px solid rgba(255,255,255,0.1); background:rgba(255,255,255,0.02);">
                <div class="balance-label">${_a(['🪙 회원 총 Crypto 잔액 (출금 대기)', '🪙 Members Total Crypto (Potential Withdrawals)'])}</div>
                <div class="balance-value" style="font-size:1.2rem; font-weight:800; color:var(--text-primary);" id="total-member-crypto-val">...</div>
            </div>
            <div class="balance-card" style="border:1px solid rgba(76,175,80,0.3); background:linear-gradient(135deg, rgba(76,175,80,0.05) 0%, rgba(0,0,0,0) 100%);">
                <div class="balance-label">${_a(['📈 누적 배당 신청 수수료 (8%)', '📈 Accumulated Payout Fees (8%)'])}</div>
                <div class="balance-value" style="font-size:1.2rem; font-weight:800; color:var(--accent-green);" id="accumulated-payout-fees-val">...</div>
            </div>
            <div class="balance-card" style="border:1px solid rgba(76,175,80,0.3); background:linear-gradient(135deg, rgba(76,175,80,0.05) 0%, rgba(0,0,0,0) 100%);">
                <div class="balance-label">${_a(['📈 누적 USDT 출금 수수료', '📈 Accumulated USDT Withdrawal Fees'])}</div>
                <div class="balance-value" style="font-size:1.2rem; font-weight:800; color:var(--accent-green);" id="accumulated-withdrawal-fees-val">...</div>
            </div>
            <div class="balance-card" style="border:1px solid rgba(212,175,55,0.35); background:linear-gradient(135deg, rgba(212,175,55,0.06) 0%, rgba(0,0,0,0) 100%);">
                <div class="balance-label">${_a(['🪙 총 코인 배당액', '🪙 Coins Distributed'])}</div>
                <div class="balance-value" style="font-size:1.2rem; font-weight:800; color:var(--accent-gold);" id="adm-coins-dist">...</div>
            </div>
        </div>

        <div class="card">
            <div class="section-title">${_a(['👁️ 감사 로그', '👁️ Audit Logs'])}</div>
            <button class="btn-outline" style="width:100%; margin-top:10px;" onclick="showAdminList('audit')">${_a(['감사 로그 보기', 'View Audit Logs'])}</button>
        </div>

        <div class="card" style="margin-top:20px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px;">
                <div class="section-title" style="margin:0;">${_a(['🛒 제품 관리', '🛒 Product Management'])}</div>
                <button class="btn-primary" style="padding:4px 8px; font-size:0.7rem;" onclick="addProduct()">${isKo ? '+ 제품 추가' : '+ Add Product'}</button>
            </div>
            <div id="admin-products-list">${_a(['제품을 불러오는 중...', 'Loading products...'])}</div>
        </div>

            <div class="card" style="margin-top:20px;">
                <div class="section-title" style="margin-bottom:15px; display:flex; align-items:center; gap:8px;">
                    📖 ${isKo ? '운영 및 관리 매뉴얼' : 'Management & Operations Guide'}
                </div>
                <div style="display:flex; flex-direction:column; gap:10px;">
                    <div style="border:1px solid var(--border-light); border-radius:8px; background:var(--bg-primary); overflow:hidden;">
                        <button onclick="toggleAdminGuide('payout-guide')" style="width:100%; padding:15px; text-align:left; background:none; border:none; color:white; font-weight:700; display:flex; justify-content:space-between; align-items:center; cursor:pointer;">
                            <span>💸 ${isKo ? '수동 출금 처리 가이드 (Manual Payouts)' : 'Manual Payout Execution Guide'}</span>
                            <span id="payout-guide-icon" style="transition:transform 0.2s; display:inline-block;">▶</span>
                        </button>
                        <div id="payout-guide-body" style="display:none; padding:0 15px 15px 15px; font-size:0.8rem; line-height:1.6; border-top:1px solid var(--border-light); color:var(--text-secondary);">
                            <div style="margin-top:10px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 개요 및 중요 원칙' : '■ Overview & Critical Rules'}</div>
                            <p>${isKo ? '회원의 승급 실적(사이클 매출/소득)에 영향을 주지 않으면서 지갑 잔액만 수동으로 차감 및 지급 처리합니다. 분배 대상 수수료는 지사장(Branch Head, 5% 또는 사용자 정의) 및 소속 센터장(Center Head, 3% 또는 사용자 정의) 계정으로 실시간 자동 분할 적립됩니다.' : 'Manually deducts and pays out wallet balances without affecting member cycle sales/income (qualifications). Fees are split and credited in real time to the Branch Head (usazeus1@gmail.com, default 5%) and the corresponding Center Head (default 3%).'}</p>
                            
                            <div style="margin-top:10px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 사용 방법 (Steps to Use)' : '■ Step-by-Step Instructions'}</div>
                            <ol style="margin-left:20px; padding-left:0;">
                                <li>${isKo ? '<strong>회원 목록 관리</strong> 버튼을 클릭하여 회원 관리 리스트를 엽니다.' : 'Click <strong>Managing Members</strong> to open the member management list.'}</li>
                                <li>${isKo ? '지급을 진행할 회원 옆에 있는 노란색 <strong>출금 (Payout)</strong> 버튼을 클릭합니다.' : 'Click the yellow <strong>Payout</strong> button next to the desired member.'}</li>
                                <li>${isKo ? '<strong>지정 금액 출금 (Fixed)</strong> 또는 <strong>지갑 전액 출금 (All)</strong> 중 하나를 선택합니다.' : 'Select either <strong>Fixed Payout Amount</strong> or <strong>Full Wallet Balance</strong>.'}</li>
                                <li>${isKo ? '지사장/센터장 수수료율이나 금액을 설정하고 실시간 계산 내역을 확인합니다.' : 'Configure Branch/Center fees and review the real-time calculated breakdown.'}</li>
                                <li>${isKo ? '회계 감사를 위한 <strong>비고/적요 사항</strong>을 입력하고 실행을 누릅니다.' : 'Enter <strong>Accounting Remarks</strong> (required) and click execute.'}</li>
                            </ol>
                        </div>
                    </div>
                    <div style="border:1px solid var(--border-light); border-radius:8px; background:var(--bg-primary); overflow:hidden;">
                        <button onclick="toggleAdminGuide('ranker-guide')" style="width:100%; padding:15px; text-align:left; background:none; border:none; color:white; font-weight:700; display:flex; justify-content:space-between; align-items:center; cursor:pointer;">
                            <span>⭐ ${isKo ? '우수 직급자 관리 가이드 (High Rankers)' : 'High Ranker Management Guide'}</span>
                            <span id="ranker-guide-icon" style="transition:transform 0.2s; display:inline-block;">▶</span>
                        </button>
                        <div id="ranker-guide-body" style="display:none; padding:0 15px 15px 15px; font-size:0.8rem; line-height:1.6; border-top:1px solid var(--border-light); color:var(--text-secondary);">
                            <div style="margin-top:10px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 우수 직급자 관리 및 승급 기준 안내' : '■ High Rankers Overview & Promotion Standards'}</div>
                            <p>${isKo ? '우수 직급자 관리 기능은 회사의 핵심 성과자인 1-Star, 2-Star, 3-Star 및 디렉터 이상(Director, Master, Globalist) 회원들의 자격 유무와 승격 시점을 추적하고 관리하기 위한 대시보드입니다. 승급은 회원들의 누적 매출 실적과 추천 조건 등에 따라 실시간으로 평가됩니다.' : 'The High Ranker Management tool allows administrators to track, monitor, and audit the qualification state and promotion dates of 1-Star, 2-Star, 3-Star, and Director-level (Director, Master, Globalist) members. Promotions are processed dynamically in real-time based on cumulative sales volume and sponsoring rules.'}</p>
                            
                            <div style="margin-top:10px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 사용 방법 (Steps to Use)' : '■ Step-by-Step Instructions'}</div>
                            <ol style="margin-left:20px; padding-left:0;">
                                <li>${isKo ? '회원 관리 카드에서 <strong>우수 직급자 관리 (⭐)</strong> 버튼을 클릭하여 전용 관리 모달창을 엽니다.' : 'Click <strong>High Ranker Management (⭐)</strong> from the Members card to open the specialized modal.'}</li>
                                <li>${isKo ? '직급자 목록에서 회원의 이름, 이메일, 현재 직급, 달성 일시(최초 직급 수당 거래일 기준 우선 추정), 그리고 누적 매출액을 확인합니다.' : 'Review the member name, email, current rank, qualification date (estimated based on the first rank bonus payout transaction or order completion), and accumulated sales.'}</li>
                                <li>${isKo ? '상단의 실시간 검색창을 이용해 특정 직급자를 이름, 이메일, TeloX ID 등으로 손쉽게 검색 및 필터링할 수 있습니다.' : 'Use the search bar at the top to filter rankers instantly by name, email, or TeloX ID.'}</li>
                                <li>${isKo ? '직급 임의 조정이나 상태값 수정이 필요한 경우, <strong>편집 (Edit)</strong> 버튼을 클릭해 직급 필드를 직접 수동 수정할 수 있습니다.' : 'If manual override or status updates are required, click the <strong>Edit</strong> button next to the member to manually edit their rank and details.'}</li>
                            </ol>
                        </div>
                    </div>
                    <div style="border:1px solid var(--border-light); border-radius:8px; background:var(--bg-primary); overflow:hidden;">
                        <button onclick="toggleAdminGuide('energy-guide')" style="width:100%; padding:15px; text-align:left; background:none; border:none; color:white; font-weight:700; display:flex; justify-content:space-between; align-items:center; cursor:pointer;">
                            <span>⚡ ${isKo ? 'TRON Energy 스테이킹 가이드 (USDT 가스비 절감)' : 'TRON Energy Staking Guide (USDT Gas Fee Reduction)'}</span>
                            <span id="energy-guide-icon" style="transition:transform 0.2s; display:inline-block;">▶</span>
                        </button>
                        <div id="energy-guide-body" style="display:none; padding:0 15px 15px 15px; font-size:0.8rem; line-height:1.6; border-top:1px solid var(--border-light); color:var(--text-secondary);">
                            <div style="margin-top:10px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 현재 USDT 출금 수수료 구조' : '■ Current USDT Withdrawal Fee Structure'}</div>
                            <div style="margin:8px 0; padding:10px; background:rgba(255,215,0,0.04); border-radius:8px; border:1px solid rgba(255,215,0,0.15);">
                                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:6px; font-size:0.75rem;">
                                    <div>${isKo ? '출금 수수료:' : 'Withdrawal fee:'}</div>
                                    <div style="font-weight:700; color:var(--accent-gold);">$5.00 ${isKo ? '첫 회' : 'first'} / $3.00 ${isKo ? '이후' : 'after'}</div>
                                    <div>${isKo ? '가스 수수료:' : 'Gas fee:'}</div>
                                    <div style="font-weight:700;">$7.00 TRC-20 / $1.50 BEP-20</div>
                                    <div>${isKo ? '최소 출금 금액:' : 'Min withdrawal:'}</div>
                                    <div style="font-weight:700;">$100.00 USDT</div>
                                    <div>${isKo ? '송금 경로:' : 'Route:'}</div>
                                    <div style="font-weight:700;">${isKo ? '법인 → 회원 지갑 → 외부' : 'corporate → member wallet → external'}</div>
                                </div>
                            </div>

                            <div style="margin-top:12px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ Energy 스테이킹이란?' : '■ What is Energy Staking?'}</div>
                            <p>${isKo ? 'TRON 네트워크에서 TRC-20 USDT 전송에는 약 65,000 Energy가 필요합니다. Energy가 없으면 약 27 TRX (~$8.70)가 소모됩니다. 그러나 <strong>TRX를 스테이킹(동결)</strong>하면 매일 무료 Energy를 받아 가스비를 ~$0.30 이하로 줄일 수 있습니다.' : 'A TRC-20 USDT transfer on TRON requires ~65,000 Energy. Without Energy, it burns ~27 TRX (~$8.70). By <strong>staking (freezing) TRX</strong>, the corporate wallet gets free daily Energy, reducing actual gas to ~$0.30 or less.'}</p>

                            <div style="margin-top:12px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 스테이킹 방법' : '■ How to Stake TRX for Energy'}</div>
                            <ol style="margin-left:20px; padding-left:0;">
                                <li>${isKo ? '<strong>TronLink</strong> 또는 <strong>TronScan</strong>에서 법인 지갑 로그인' : 'Log into the corporate wallet via <strong>TronLink</strong> or <strong>TronScan.org</strong>'}</li>
                                <li>${isKo ? '<strong>동결 (Freeze)</strong> → <strong>Energy</strong> 선택' : 'Go to <strong>Freeze</strong> → Select <strong>Energy</strong>'}</li>
                                <li>${isKo ? '동결할 TRX 금액 입력 (아래 추천 참조)' : 'Enter the TRX amount to freeze (see recommendations below)'}</li>
                                <li>${isKo ? '거래 서명 및 확인 → 14일 후 해동 가능 (원금 회수)' : 'Sign and confirm → Unstake after 14 days to recover funds'}</li>
                            </ol>

                            <div style="margin-top:12px; font-weight:600; color:var(--accent-gold);">${isKo ? '■ 추천 스테이킹 금액' : '■ Recommended Staking Amounts'}</div>
                            <table style="width:100%; border-collapse:collapse; font-size:0.75rem; margin-top:6px;">
                                <tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);">
                                    <th style="padding:6px; text-align:left;">${isKo ? '스테이킹 금액' : 'Stake Amount'}</th>
                                    <th style="padding:6px; text-align:left;">${isKo ? '비용 (USD)' : 'Cost (USD)'}</th>
                                    <th style="padding:6px; text-align:left;">${isKo ? '일일 전송 가능' : 'Transfers/Day'}</th>
                                    <th style="padding:6px; text-align:left;">${isKo ? '회원 수수료' : 'Member Fee'}</th>
                                </tr>
                                <tr style="border-bottom:1px solid var(--border-light);">
                                    <td style="padding:6px; font-weight:700;">5,000 TRX</td>
                                    <td style="padding:6px;">~$1,600</td>
                                    <td style="padding:6px;">~1</td>
                                    <td style="padding:6px; color:var(--accent-green); font-weight:700;">$5.00</td>
                                </tr>
                                <tr style="border-bottom:1px solid var(--border-light);">
                                    <td style="padding:6px; font-weight:700;">15,000 TRX</td>
                                    <td style="padding:6px;">~$4,800</td>
                                    <td style="padding:6px;">~3</td>
                                    <td style="padding:6px; color:var(--accent-green); font-weight:700;">$5.00</td>
                                </tr>
                                <tr>
                                    <td style="padding:6px; font-weight:700;">50,000 TRX</td>
                                    <td style="padding:6px;">~$16,000</td>
                                    <td style="padding:6px;">~10</td>
                                    <td style="padding:6px; color:var(--accent-green); font-weight:700;">$5.00</td>
                                </tr>
                            </table>
                            <p style="font-size:0.7rem; color:var(--accent-gold); margin-top:8px; font-weight:600;">
                                ${isKo ? '💡 스테이킹된 TRX는 소비되지 않습니다! 14일 후 언제든 해동하여 전액 회수 가능합니다.' : '💡 Staked TRX is NOT consumed! You can unstake and recover 100% after 14 days.'}
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // --- Async data fill: all API calls fire in parallel, DOM updates on arrival ---
        const _set = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
        const _txt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };

        // 1) Stats (fast)
        api.getAdminStatsFull().then(stats => {
            if (!stats || !document.getElementById('adm-total-users')) return;
            _txt('adm-total-users', stats.total_users || 0);
            _txt('adm-total-orders', stats.total_orders || 0);
            _txt('adm-total-sales', '$' + fmt(stats.total_sales || 0, 0));
            _txt('adm-coins-dist', fmt(stats.total_coins_distributed || 0, 0));
            _txt('adm-ledger-sales', '$' + fmt(stats.total_sales || 0, 0));
            _txt('adm-today-dividend', '$' + fmt(stats.today_total_dividend || 0));
            _txt('adm-today-breakdown',
                `💎 ${_a(['데일리 수당','Bonus'])}: $${fmt(stats.today_daily_dividend||0)} · ` +
                `💰 ${_a(['수수료','Comm'])}: $${fmt(stats.today_commission||0)} · ` +
                `🎖️ ${_a(['직급 수당','Rank'])}: $${fmt(stats.today_rank_bonus||0)}`);
        }).catch(() => {});

        // 2) Pending counts (needed for badges + action-required)
        function _updateBadges(counts) {
            const { pendingPayouts, pendingUsdt, pendingWallets, pendingOrders, pendingEmailReqs } = counts;
            const totalPending = pendingPayouts + pendingUsdt;
            _set('adm-members-btn', `<span>${_a(['회원 목록 관리','Managing Members'])}</span>` +
                (pendingWallets > 0 ? `<span style="background:var(--accent-red);color:white;font-size:0.65rem;font-weight:700;padding:2px 6px;border-radius:10px;line-height:1.2;">${pendingWallets}</span>` : ''));
            _set('adm-orders-btn', `<span>${_a(['주문 관리','Manage Orders'])}</span>` +
                (pendingOrders > 0 ? `<span style="background:var(--accent-red);color:white;font-size:0.65rem;font-weight:700;padding:2px 6px;border-radius:10px;line-height:1.2;">${pendingOrders}</span>` : ''));
            _set('adm-payout-btn', `<span>💳 ${_a(['출금 관리','Payout Management'])}</span>` +
                (totalPending > 0 ? `<span style="background:var(--accent-red);color:white;font-size:0.65rem;font-weight:700;padding:2px 6px;border-radius:10px;line-height:1.2;">${totalPending}</span>` : ''));
            _set('adm-email-btn', `📧 ${_a(['@teloxlife.com 이메일 관리','@teloxlife.com Email Management'])}` +
                (pendingEmailReqs > 0 ? `<span style="background:var(--accent-red);color:white;font-size:0.65rem;font-weight:700;padding:2px 6px;border-radius:10px;line-height:1.2;">${pendingEmailReqs}</span>` : ''));

            // Action Required section
            const ar = document.getElementById('admin-action-required');
            if (ar) ar.innerHTML = '';
        }

        const counts = { pendingPayouts: 0, pendingUsdt: 0, pendingWallets: 0, pendingOrders: 0, pendingEmailReqs: 0 };
        api.getAdminPayoutRequests().then(d => { const a = Array.isArray(d) ? d : []; counts.pendingPayouts = a.filter(r => r.status === 'PENDING').length; _updateBadges(counts); }).catch(() => {});
        api.adminGetUsdtWithdrawals().then(d => { const a = Array.isArray(d) ? d : []; counts.pendingUsdt = a.filter(w => w.status === 'pending').length; _updateBadges(counts); }).catch(() => {});
        api.getAdminUsers(1, 5000).then(d => { const res = d; const a = Array.isArray(res) ? res : (res.data || []); counts.pendingWallets = a.filter(u => u.usdt_wallet_status === 'REQUESTED' || u.usdt_bep20_wallet_status === 'REQUESTED').length; _updateBadges(counts); }).catch(() => {});
        api.getAdminOrders().then(d => { const a = Array.isArray(d) ? d : []; counts.pendingOrders = a.filter(o => o.status === 'PENDING').length; _updateBadges(counts); }).catch(() => {});
        api.adminListEmailRequests('PENDING').then(d => { counts.pendingEmailReqs = Array.isArray(d) ? d.length : 0; _updateBadges(counts); }).catch(() => {});

        // 3) Products (already async, fire-and-forget)
        renderAdminProductsList();

        // 4) Corporate balances (already async with 30s polling)
        async function refreshCorporateBalances() {
            const isKoNow = state.currentLang === 'ko';
            const fmtBal = (v, d = 2) => {
                const n = Number(v);
                return (isFinite(n) && n > 0) ? fmt(n, d) : '--';
            };
            try {
                const resp = await fetch('/api/admin/corporate-wallet-status', { method: 'GET', headers: { 'Authorization': 'Bearer ' + state.token } });
                if (resp.ok) {
                    const data = await resp.json();
                    const trc = data.trc20_receive_usdt || 0;
                    const bep = data.bep20_receive_usdt || 0;
                    const total = data.corporate_usdt_total || 0;
                    _txt('corporate-usdt-total-val', fmtBal(total) + ' USDT');
                    _txt('corp-trc-usdt-val', fmtBal(trc));
                    _txt('corp-bep-usdt-val', fmtBal(bep));
                    const trcSend = document.getElementById('corp-trc-send-val');
                    const bepSend = document.getElementById('corp-bep-send-val');
                    if (trcSend) trcSend.textContent = fmtBal(data.trc20_send_usdt || 0);
                    if (bepSend) bepSend.textContent = fmtBal(data.bep20_send_usdt || 0);
                    const trxEl = document.getElementById('corp-trx-mini');
                    const bnbEl = document.getElementById('corp-bnb-mini');
                    const trx = data.trx_balance || 0;
                    const bnb = data.bep20_bnb_balance || 0;
                    const gasMini = document.getElementById('gas-status-mini');
                    const trxLow = trx < 100, bnbLow = bnb < 0.2;
                    const urgent = trx < 50 || bnb < 0.05;
                    const gasStates = [];
                    if (trxEl) {
                        const trxWarn = trx < 100;
                        trxEl.innerHTML = '⛽ TRX: <span style="color:' + (trxWarn ? 'var(--accent-red)' : '#46c96c') + ';font-weight:' + (trxWarn ? '800' : '700') + '">' + fmt(trx, 0) + '</span>'
                            + (trxWarn
                                ? ' <span style="color:var(--accent-red); font-size:0.65rem;">⚠️ ' + (isKoNow ? '가스 부족 — 탭하여 방법 보기' : 'FUEL LOW — tap for details') + '</span>'
                                : ' <span style="color:#46c96c; font-size:0.65rem;">✓</span>')
                            + (data.available_energy ? ' | ⚡ ' + (data.available_energy >= 1000 ? (data.available_energy/1000).toFixed(1)+'k' : data.available_energy.toLocaleString()) : '');
                    }
                    if (bnbEl) {
                        const bnbWarn = bnb < 0.2;
                        bnbEl.innerHTML = '⛽ BNB: <span style="color:' + (bnbWarn ? 'var(--accent-red)' : '#46c96c') + ';font-weight:' + (bnbWarn ? '800' : '700') + '">' + fmt(bnb, 3) + '</span>'
                            + (bnbWarn
                                ? ' <span style="color:var(--accent-red); font-size:0.65rem;">⚠️ ' + (isKoNow ? '가스 부족 — 탭하여 방법 보기' : 'FUEL LOW — tap for details') + '</span>'
                                : ' <span style="color:#46c96c; font-size:0.65rem;">✓</span>');
                    }
                    if (gasMini) {
                        const warns = [];
                        if (trxLow) warns.push('TRX');
                        if (bnbLow) warns.push('BNB');
                        if (warns.length) {
                            gasMini.innerHTML = '<span style="color:var(--accent-red); background:rgba(239,68,68,0.1); border:1px solid rgba(239,68,68,0.35); padding:3px 9px; border-radius:12px; font-weight:800; font-size:0.7rem;">⛽ ' + warns.join(' / ') + ' ' + (isKoNow ? '가스 부족' : 'FUEL LOW') + ' ⚠️</span>';
                        } else {
                            gasMini.innerHTML = '<span style="color:#46c96c; background:rgba(70,201,108,0.08); border:1px solid rgba(70,201,108,0.25); padding:3px 9px; border-radius:12px; font-weight:700; font-size:0.7rem;">⛽ ' + (isKoNow ? '가스 정상' : 'Gas OK') + ' ✓</span>';
                        }
                    }
                    const elUp = document.getElementById('corporate-balance-updated');
                    if (elUp && data.cache_last_updated) { try { const d = new Date(data.cache_last_updated); elUp.textContent = isKoNow ? '🔄 ' + d.toLocaleTimeString() + ' 갱신' : '🔄 Updated ' + d.toLocaleTimeString(); elUp.style.color = 'var(--accent-green)'; } catch(e) {} }
                    _txt('total-member-cash-val', '$' + fmt(data.total_member_cash, 2));
                    _txt('total-member-crypto-val', '$' + fmt(data.total_member_crypto, 2));
                    _txt('accumulated-payout-fees-val', '$' + fmt(data.total_payout_fees, 2));
                    _txt('accumulated-withdrawal-fees-val', '$' + fmt(data.total_withdrawal_fees, 2));
                    // ── Wallet breakdown table (incl. secured Trust Wallet) ──
                    const wtEl = document.getElementById('corp-wallets-table');
                    if (wtEl) {
                        const wallets = Array.isArray(data.wallets) ? data.wallets : [];
                        if (wallets.length) {
                            const short = (a) => a ? a.slice(0, 6) + '…' + a.slice(-4) : '-';
                            const rows = wallets.map(w => {
                                const isSecured = w.role === 'secured';
                                const gas = (w.native_balance > 0) ? fmt(w.native_balance, w.native_symbol === 'TRX' ? 0 : 3) + ' ' + w.native_symbol : '-';
                                return `<div style="display:flex; align-items:center; gap:8px; padding:5px 8px; border-bottom:1px solid var(--border-light); font-size:0.7rem; border-radius:6px; ${isSecured ? 'background:rgba(76,175,80,0.07); border:1px solid rgba(76,175,80,0.35); margin-bottom:4px;' : ''}">
                                    <span style="font-weight:700; width:130px; flex-shrink:0; ${isSecured ? 'color:var(--accent-green);' : ''}">${w.label}${isSecured ? ' 🔒' : ''}</span>
                                    <span style="color:var(--text-secondary); width:64px; flex-shrink:0;">${w.network}</span>
                                    <code style="font-family:monospace; color:var(--accent-gold); flex:1; word-break:break-all;">${short(w.address)}</code>
                                    <span style="font-weight:800; width:90px; text-align:right; flex-shrink:0; color:${isSecured ? 'var(--accent-green)' : 'var(--text-primary)'};">$${fmtBal(w.usdt)}</span>
                                    <span style="width:90px; text-align:right; flex-shrink:0; color:var(--text-secondary);">⛽ ${gas}</span>
                                </div>`;
                            }).join('');
                            wtEl.innerHTML = `<div style="font-size:0.65rem; color:var(--text-secondary); font-weight:700; margin-bottom:4px;">${isKoNow ? '📒 전체 지갑 모니터링' : '📒 All Wallet Balances'}</div>` + rows;
                        } else {
                            wtEl.innerHTML = '';
                        }
                    }
                    window._gasData = { trx, bnb, trc, bep, available_energy: data.available_energy, bnb_price: data.bnb_price, trx_price: data.trx_price };
                }
            } catch (e) { console.error('Failed to fetch corporate status:', e); }
        }
        refreshCorporateBalances();
        if (window._adminBalanceInterval) clearInterval(window._adminBalanceInterval);
        window._adminBalanceInterval = setInterval(() => {
            if (document.getElementById('corporate-usdt-total-val')) refreshCorporateBalances();
            else { clearInterval(window._adminBalanceInterval); window._adminBalanceInterval = null; }
        }, 30000);
        window.refreshCorporateBalances = refreshCorporateBalances;
};

window.showGasWarningModal = async function () {
    const isKo = state.currentLang === 'ko';
    const _a = (s) => isKo ? s[0] : s[1];
    const g = window._gasData || {};
    const trx = g.trx || 0, bnb = g.bnb || 0;
    const energy = g.available_energy || 0;
    const trcUsdt = g.trc || 0, bepUsdt = g.bep || 0;
    const trxPrice = g.trx_price || 0.14, bnbPrice = g.bnb_price || 610;
    const trxUsd = trx * trxPrice, bnbUsdVal = bnb * bnbPrice;

    // Real per-operation costs (current market prices)
    const TRX_PER_TRC20_TX = 27;                       // TRX burned for a TRC-20 transfer without Energy
    const trxPerTxUsd = TRX_PER_TRC20_TX * trxPrice;   // ~$3.78 at $0.14
    const trxOps = TRX_PER_TRC20_TX > 0 ? Math.floor(trx / TRX_PER_TRC20_TX) : 0;

    const BNB_PER_BEP20_TX = 0.0003;                   // ~$0.18 gas per BEP-20 USDT transfer
    const bnbPerIssuance = 45 / bnbPrice;              // BNB needed per member BEP-20 issuance
    const bnbIssuances = bnbPerIssuance > 0 ? Math.floor(bnb / bnbPerIssuance) : 0;
    const bnbTx = BNB_PER_BEP20_TX > 0 ? Math.floor(bnb / BNB_PER_BEP20_TX) : 0;

    const trxHealthy = trx >= 100, bnbHealthy = bnb >= 0.2;
    const trxStatus = trxHealthy ? _a(['정상', 'Healthy']) : _a(['충전 필요', 'Fuel Low']);
    const bnbStatus = bnbHealthy ? _a(['정상', 'Healthy']) : _a(['충전 필요', 'Fuel Low']);
    const trxOpsNote = isKo
        ? `(현재 TRX ${fmt(trx, 0)} ÷ ${TRX_PER_TRC20_TX})`
        : `(current TRX ${fmt(trx, 0)} ÷ ${TRX_PER_TRC20_TX})`;
    const bnbTxNote = isKo
        ? `(현재 BNB ${fmt(bnb, 3)})`
        : `(current BNB ${fmt(bnb, 3)})`;

    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:600px; text-align:left; max-height:90vh; overflow-y:auto;">
                <h2 style="color:var(--accent-gold); text-align:center; font-size:1.25rem;">⛽ ${_a(['회사 가스비 현황 및 충전 안내', 'Corporate Gas Status & Refuel Guide'])}</h2>
                <div style="font-size:0.7rem; color:var(--text-secondary); text-align:center; margin-top:-4px; margin-bottom:12px;">${_a(['실시간 블록체인 잔액 기준', 'Based on live blockchain balances'])}</div>

                <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:12px;">
                    <div style="background:rgba(215,150,70,0.06); border:1px solid ${trxHealthy ? 'rgba(215,150,70,0.25)' : 'var(--accent-red)'}; border-radius:10px; padding:12px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">🟫 TRON (TRC-20 USDT)</div>
                        <div style="font-size:1.4rem; font-weight:800; color:${trxHealthy ? '#c78b4a' : 'var(--accent-red)'};">${fmt(trx, 0)} TRX</div>
                        <div style="font-size:0.72rem; color:var(--text-secondary);">≈ $${fmt(trxUsd, 0)} @ $${trxPrice.toFixed(2)} ${_a(['/TRX', '/TRX'])}</div>
                        <div style="font-size:0.72rem; color:var(--text-secondary);">⚡ Energy: ${fmt(energy, 0)}</div>
                        <div style="font-size:0.72rem; font-weight:800; color:${trxHealthy ? '#46c96c' : 'var(--accent-red)'}; margin-top:4px;">${trxHealthy ? '✓' : '⚠️'} ${trxStatus}</div>
                    </div>
                    <div style="background:rgba(240,185,11,0.06); border:1px solid ${bnbHealthy ? 'rgba(240,185,11,0.25)' : 'var(--accent-red)'}; border-radius:10px; padding:12px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">🟨 BNB Smart Chain (BEP-20)</div>
                        <div style="font-size:1.4rem; font-weight:800; color:${bnbHealthy ? '#F0B90B' : 'var(--accent-red)'};">${fmt(bnb, 3)} BNB</div>
                        <div style="font-size:0.72rem; color:var(--text-secondary);">≈ $${fmt(bnbUsdVal, 0)} @ $${fmt(bnbPrice, 0)} ${_a(['/BNB', '/BNB'])}</div>
                        <div style="font-size:0.72rem; color:var(--text-secondary);">🟨 USDT: $${fmt(bepUsdt, 0)}</div>
                        <div style="font-size:0.72rem; font-weight:800; color:${bnbHealthy ? '#46c96c' : 'var(--accent-red)'}; margin-top:4px;">${bnbHealthy ? '✓' : '⚠️'} ${bnbStatus}</div>
                    </div>
                </div>

                <div style="background:rgba(255,255,255,0.05); border:1px solid var(--border-light); border-radius:10px; padding:12px; margin-bottom:12px;">
                    <div style="font-size:0.85rem; font-weight:800; color:var(--text-primary); margin-bottom:2px;">💰 ${_a(['보유 자산 합계', 'Current Holdings'])}</div>
                    <div style="font-size:0.78rem; color:var(--text-secondary); line-height:1.7;">
                        · ${_a(['회사 USDT (TRC-20):', 'Corporate USDT (TRC-20):'])} <b style="color:#c78b4a;">$${fmt(trcUsdt, 2)}</b><br>
                        · ${_a(['회사 USDT (BEP-20):', 'Corporate USDT (BEP-20):'])} <b style="color:#F0B90B;">$${fmt(bepUsdt, 2)}</b><br>
                        · ${_a(['USDT 합계:', 'USDT Total:'])} <b>$${fmt(trcUsdt + bepUsdt, 2)}</b> &nbsp;·&nbsp; ⛽ ${_a(['TRX', 'TRX'])}: <b>${fmt(trx, 0)} ≈ $${fmt(trxUsd, 0)}</b> &nbsp;·&nbsp; ⛽ ${_a(['BNB', 'BNB'])}: <b>${fmt(bnb, 3)} ≈ $${fmt(bnbUsdVal, 0)}</b>
                    </div>
                </div>

                <div style="background:rgba(255,255,255,0.03); border:1px solid var(--border-light); border-radius:10px; padding:12px; margin-bottom:12px; font-size:0.8rem; line-height:1.7; color:var(--text-secondary);">
                    <div style="font-weight:800; color:var(--text-primary); margin-bottom:4px;">ℹ️ ${_a(['가스비 실제 상황 (현재 시세 기준)', 'Real Gas Situation (at current prices)'])}</div>
                    <div style="font-size:0.78rem;">
                        · 🟫 <b>TRC-20</b>: ${_a([
                            '회사가 회원 USDT 입·출금 1건 실행 시, Energy 부족분은 TRX로 소진됩니다. 현재 시세($${trxPrice.toFixed(2)}/TRX) 기준 <b>1건 ≈ ${TRX_PER_TRC20_TX} TRX ≈ $${trxPerTxUsd.toFixed(2)}</b>.',
                            'Each TRC-20 USDT transfer by the company burns TRX for the Energy shortfall. At $${trxPrice.toFixed(2)}/TRX: <b>~${TRX_PER_TRC20_TX} TRX ≈ $${trxPerTxUsd.toFixed(2)} per transfer</b>.'
                        ])}<br>
                        · 🟨 <b>BEP-20</b>: ${_a([
                            '전송 1건 가스비 <b>약 $0.18</b> (BNB ${BNB_PER_BEP20_TX}), 회원 BEP-20 지갑 발급 1건당 <b>$45 상당 BNB ≈ ${bnbPerIssuance.toFixed(4)} BNB</b>를 회원 지갑에 지급.',
                            'Each transfer uses <b>~$${(BNB_PER_BEP20_TX * bnbPrice).toFixed(2)}</b> gas (${BNB_PER_BEP20_TX} BNB), and each member BEP-20 wallet issuance funds <b>$45 of BNB ≈ ${bnbPerIssuance.toFixed(4)} BNB</b> into the member\'s wallet.'
                        ])}
                    </div>
                </div>

                <div style="background:rgba(52,211,153,0.06); border:1px solid rgba(52,211,153,0.25); border-radius:10px; padding:12px; margin-bottom:12px;">
                    <div style="font-weight:800; color:var(--accent-green); margin-bottom:4px; font-size:0.85rem;">⛽ ${_a(['현재 가스비로 가능한 거래량', 'What Current Gas Supports'])}</div>
                    <div style="font-size:0.8rem; color:var(--text-secondary); line-height:1.8;">
                        · 🟫 ${_a(['TRC-20 전송', 'TRC-20 transfers'])}: <b style="color:var(--text-primary);">~${trxOps.toLocaleString()} 건</b> ${trxOpsNote}<br>
                        · 🟨 ${_a(['BEP-20 전송', 'BEP-20 transfers'])}: <b style="color:var(--text-primary);">~${bnbTx.toLocaleString()} 건</b> ${bnbTxNote}<br>
                        · 🆕 ${_a(['회원 BEP-20 지갑 발급', 'Member BEP-20 wallet issuances'])}: <b style="color:${bnbIssuances > 0 ? 'var(--text-primary)' : 'var(--accent-red)'};">${bnbIssuances} 건</b> ${_a(['($45 BNB/건)', '($45 BNB each)'])}
                    </div>
                </div>

                <div style="margin-bottom:12px;">
                    <div style="font-weight:700; color:var(--accent-gold); margin-bottom:6px; font-size:0.85rem;">🧰 ${_a(['충전 방법 (권장)', 'How to Refuel (Recommended)'])}</div>
                    <table style="width:100%; border-collapse:collapse; font-size:0.75rem;">
                        <tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);">
                            <th style="padding:6px; text-align:left;">${_a(['네트워크', 'Network'])}</th>
                            <th style="padding:6px; text-align:left;">${_a(['회사 지갑 주소', 'Corporate Address'])}</th>
                            <th style="padding:6px; text-align:left;">${_a(['권장 보유량', 'Recommended'])}</th>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:7px; color:#c78b4a; font-weight:700; white-space:nowrap;">TRON</td>
                            <td style="padding:7px;"><code style="font-family:monospace; font-size:0.68rem; word-break:break-all;">TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE</code> <button class="icon-btn" style="padding:1px 5px; font-size:0.6rem; cursor:pointer;" onclick="copyText(\'TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE\')">📋</button></td>
                            <td style="padding:7px; font-weight:700;">${_a(['스테이킹 15,000 + 잔액 5,000', 'Stake 15K + hold 5K'])}</td>
                        </tr>
                        <tr>
                            <td style="padding:7px; color:#F0B90B; font-weight:700; white-space:nowrap;">BSC</td>
                            <td style="padding:7px;"><code style="font-family:monospace; font-size:0.68rem; word-break:break-all;">0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c</code> <button class="icon-btn" style="padding:1px 5px; font-size:0.6rem; cursor:pointer;" onclick="copyText(\'0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c\')">📋</button></td>
                            <td style="padding:7px; font-weight:700;">${_a(['최소 1 BNB, 발급 전 6 BNB', 'Min 1 BNB, 6 BNB before issuances'])}</td>
                        </tr>
                    </table>
                </div>

                <div style="background:rgba(240,185,11,0.05); border:1px solid rgba(240,185,11,0.3); border-radius:10px; padding:12px; margin-bottom:12px;">
                    <div style="font-weight:800; color:var(--accent-gold); margin-bottom:4px; font-size:0.85rem;">🛢️ ${_a(['BNB 가스 충전 (형제 지갑 이동)', 'Refuel BNB (Transfer from Sibling Wallet)'])}</div>
                    <div style="font-size:0.72rem; color:var(--text-secondary); margin-bottom:8px; line-height:1.6;">
                        ${_a([
                            '회사 BEP-20 지갑의 BNB를 보충합니다. 형제(회원) 커스터디 지갑에서 보유 BNB를 회사 지갑으로 이동시켜 BSC 가스비를 확보합니다. (기본 소스: json4rest, DERIVATION INDEX 108)',
                            'Top up the corporate BSC wallet by moving native BNB from a sibling custodial wallet. (Default source: json4rest, derivation index 108).'
                        ])}<br>
                        🟨 ${_a(['BEP-20 USDT 보유:', 'BEP-20 USDT held:'])} <b style="color:#F0B90B;">$${fmt(bepUsdt, 2)}</b> &nbsp;·&nbsp; ⛽ ${_a(['현재 BNB:', 'Current BNB:'])} <b style="color:${bnbHealthy ? '#46c96c' : 'var(--accent-red)'};">${fmt(bnb, 4)}</b> ≈ $${fmt(bnbUsdVal, 0)}
                    </div>
                    <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-bottom:8px;">
                        <input id="refuel-usdt-input" type="number" min="0.01" step="0.01" value="0.05" style="flex:1; min-width:130px; padding:8px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:var(--text-primary); font-size:0.8rem;" placeholder="${_a(['BNB 목표 잔액', 'Target BNB balance'])}" oninput="refuelBnbQuote()">
                        <button class="btn-outline" style="padding:7px 10px; font-size:0.72rem;" onclick="setRefuelAmount(0.05)">0.05 BNB</button>
                        <button class="btn-outline" style="padding:7px 10px; font-size:0.72rem;" onclick="setRefuelAmount(0.10)">0.10 BNB</button>
                        <button class="btn-outline" style="padding:7px 10px; font-size:0.72rem;" onclick="setRefuelAmount(0.20)">0.20 BNB</button>
                    </div>
                    <div id="refuel-quote" style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:8px;">${_a(['목표 BNB 잔액을 입력하면 현재 회사 BNB와 부족분을 표시합니다.', 'Enter the target BNB balance to preview the corporate shortfall.'])}</div>
                    <button class="btn-primary" style="width:100%; padding:10px; background:linear-gradient(135deg,#F0B90B,#c78b4a); color:black; font-weight:800;" id="refuel-bnb-btn" onclick="return doRefuelBnb(this)">🛢️ ${_a(['BNB 충전하기 (이동 실행)', 'Refuel BNB (Transfer)'])}</button>
                    <div id="refuel-result" style="margin-top:8px;"></div>
                </div>

<div style="background:rgba(255,183,77,0.07); border:1px solid rgba(255,183,77,0.3); border-radius:8px; padding:12px; font-size:0.8rem; color:var(--text-secondary); line-height:1.7; margin-bottom:15px;">
                    <div style="font-weight:800; color:var(--accent-gold); margin-bottom:4px;">💡 ${_a(['요약 (현재 보유 기준)', 'Summary (current holdings)'])}</div>
                    <div>
                        · 🟫 <b style="color:${trxHealthy ? '#46c96c' : 'var(--accent-red)'};">${fmt(trx, 0)} TRX</b> ${_a(['≈', '≈'])} <b>$${fmt(trxUsd, 0)}</b> → ${_a(['TRC-20 전송', 'TRC-20 transfers'])} <b>~${trxOps.toLocaleString()} 건</b> ${trxHealthy ? '' : `<span style="color:var(--accent-red); font-weight:800;">&nbsp;⚠️ ${_a(['충전 권장', 'REFUEL'])}</span>`}<br>
                        · 🟨 <b style="color:${bnbHealthy ? '#46c96c' : 'var(--accent-red)'};">${fmt(bnb, 3)} BNB</b> ${_a(['≈', '≈'])} <b>$${fmt(bnbUsdVal, 0)}</b> → ${_a(['BEP-20 전송', 'BEP-20 transfers'])} <b>~${bnbTx.toLocaleString()} 건</b>, ${_a(['신규 발급', 'issuances'])} <b>${bnbIssuances} 건</b>${bnbHealthy ? '' : `<span style="color:var(--accent-red); font-weight:800;">&nbsp;⚠️ ${_a(['충전 권장', 'REFUEL'])}</span>`}<br>
                        · ${_a([
                            'TRX를 스테이킹하면 무료 Energy로 TRC-20 가스비를 90% 이상 줄일 수 있습니다. 이 카드의 ⛽ 배지를 클릭해 언제든 이 안내를 보세요.',
                            'Staking TRX awards free Energy that cuts TRC-20 gas by 90%+. Click the ⛽ badge on the card to reopen this guide anytime.'
                        ])}
                    </div>
                </div>

                <button class="btn-primary" style="width:100%; padding:11px;" onclick="closeModal()">${_a(['확인', 'Got it'])}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.setRefuelAmount = function (v) {
    const el = document.getElementById('refuel-usdt-input');
    if (el) { el.value = v; window.refuelBnbQuote(); }
};

window.refuelBnbQuote = async function () {
    const el = document.getElementById('refuel-usdt-input');
    const out = document.getElementById('refuel-quote');
    if (!el || !out) return;
    const amt = parseFloat(el.value);
    if (!amt || amt <= 0) { out.innerHTML = ''; return; }
    try {
        const res = await apiCall('/api/admin/usdt/refuel-bnb', 'POST', { target_bnb: amt, dry_run: true });
        const isKo = state.currentLang === 'ko';
        if (res && res.corporate_bnb !== undefined) {
            out.innerHTML = (isKo ? '회사 BNB 현재: ' : 'Corporate BNB now: ') + '<b style="color:#F0B90B;">' + Number(res.corporate_bnb).toFixed(4) + '</b>'
                + ' &nbsp;·&nbsp; ' + (isKo ? '목표: ' : 'Target: ') + Number(res.target_bnb).toFixed(4)
                + ' &nbsp;·&nbsp; <span style="color:' + (Number(res.shortage) > 0 ? 'var(--accent-red)' : '#46c96c') + ';">' + (isKo ? '부족분: ' : 'Shortfall: ') + Number(res.shortage).toFixed(4) + ' BNB</span>';
        }
    } catch (e) {
        out.innerHTML = '<span style="color:var(--accent-red);">' + (state.currentLang === 'ko' ? '미리보기 실패' : 'Preview failed') + ': ' + (e.message || e) + '</span>';
    }
};

window.doRefuelBnb = async function (btn) {
    if (window._refuelBnbInFlight) return false;
    const el = document.getElementById('refuel-usdt-input');
    const res = document.getElementById('refuel-result');
    if (!el || !res) return false;
    const amt = parseFloat(el.value);
    if (!amt || amt <= 0) { showToast((state.currentLang === 'ko' ? '유효한 BNB 목표 잔액을 입력하세요' : 'Enter a valid target BNB balance'), 'error'); return; }
    const isKo = state.currentLang === 'ko';
    if (!confirm(isKo
        ? ('회사 BEP-20 지갑의 BNB를 목표 ' + amt + ' BNB로 채우기 위해 형제 지갑(기본 108)에서 이동을 실행하시겠습니까? 실제 블록체인 거래가 즉시 실행됩니다.')
        : ('Refuel the corporate BSC wallet to a target of ' + amt + ' BNB by moving from a sibling wallet (default 108)? This broadcasts a real on-chain transfer.'))) return;
    window._refuelBnbInFlight = true;
    if (btn) { btn.disabled = true; btn.style.opacity = '0.55'; btn.dataset._orig = btn.innerHTML; btn.innerHTML = (isKo ? '실행 중...' : 'Processing...'); }
    res.innerHTML = '<span style="color:var(--text-secondary);">⏳ ' + (isKo ? '충전 실행 중... (최대 1~2분)' : 'Refueling... (up to 1–2 min)') + '</span>';
    try {
        const r = await apiCall('/api/admin/usdt/refuel-bnb', 'POST', { target_bnb: amt });
        if (r && r.refueled === false) {
            res.innerHTML = '<span style="color:var(--accent-gold); font-weight:800;">ℹ️ ' + (r.message || 'skipped') + '</span>';
            return;
        }
        let html = '<span style="color:var(--accent-green); font-weight:800;">✓ ' + (isKo ? '충전 완료' : 'Refuel complete') + '</span> '
            + '<a href="https://bscscan.com/tx/' + r.tx_hash + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:700;">🔍 BscScan</a>'
            + '<div style="font-size:0.7rem; margin-top:4px; color:var(--text-secondary);">'
            + (isKo ? '이동 수량: ' : 'Sent ') + Number(r.amount_bnb).toFixed(4) + ' BNB '
            + (r.from_address ? '· <span style="color:#F0B90B;">' + (isKo ? '소스' : 'from') + ' ' + String(r.from_address).slice(0, 10) + '…' + String(r.from_address).slice(-6) + '</span>' : '')
            + ' · ' + (isKo ? '회사 BNB: ' : 'corporate BNB: ') + Number(r.corporate_bnb_before).toFixed(4) + ' → ' + Number(r.corporate_bnb_after).toFixed(4)
            + '</div>';
        res.innerHTML = html;
        if (window.refreshCorporateBalances) { window.refreshCorporateBalances(); setTimeout(() => { window.refreshCorporateBalances(); }, 8000); }
    } catch (e) {
        res.innerHTML = '<span style="color:var(--accent-red); font-weight:800;">✗ ' + (isKo ? '충전 실패' : 'Refuel failed') + '</span> <span style="font-size:0.7rem;">' + (e.message || e) + '</span>';
    } finally {
        window._refuelBnbInFlight = false;
        if (btn) { btn.disabled = false; btn.style.opacity = ''; btn.innerHTML = btn.dataset._orig || btn.innerHTML; }
    }
};

window.showAdminList = async function (type) {
    window.currentAdminListType = type;
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-height:85vh; overflow-y:auto; width:95%; max-width:1100px; padding:15px;">
        <div style="display:flex; justify-content:space-between; align-items:center; position:sticky; top:0; background:var(--bg-secondary); padding:10px 0; z-index:10; border-bottom:1px solid var(--border-light);">
            <h2 id="admin-list-title">Loading...</h2>
            <button class="icon-btn" onclick="closeModal()">&times;</button>
        </div>
        <div id="admin-list-content" style="margin-top:15px;">Fetching data...</div>
    </div></div>`;
    m.classList.remove('hidden');
    const content = document.getElementById('admin-list-content');
    const title = document.getElementById('admin-list-title');
    try {
        let html = '<div style="overflow-x:auto;"><table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">';
        if (type === 'users') {
            title.innerHTML = isKo ? '회원 목록 관리' : 'Member Management';
            const res = await api.getAdminUsers(1, 5000);
            const data = Array.isArray(res) ? res : (res.data || []);
            window.adminUsersMap = {};
            window._issuanceDepositMap = {};
            if (Array.isArray(data)) {
                data.forEach(user => {
                    window.adminUsersMap[user.id] = user;
                    if (user.issuance_status) {
                        window._issuanceDepositMap[user.id] = { status: user.issuance_status, network: user.issuance_network || 'TRC-20', external_from: user.issuance_external_from || '', deposit_tx_hash: user.issuance_deposit_tx || '' };
                    }
                });
                data.sort((a, b) => {
                    const ta = a.created_at ? new Date(a.created_at).getTime() : 0;
                    const tb = b.created_at ? new Date(b.created_at).getTime() : 0;
                    if (tb !== ta) return tb - ta;
                    const nameA = (a.full_name || '').trim();
                    const nameB = (b.full_name || '').trim();
                    return nameA.localeCompare(nameB, undefined, { numeric: true, sensitivity: 'base' });
                });
            }
            const pendingWalletCount = data.filter(u => u.usdt_wallet_status === 'REQUESTED' || u.usdt_bep20_wallet_status === 'REQUESTED').length;
            html = `
                ${pendingWalletCount > 0 ? `
                <div style="background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.2); border-radius:8px; padding:12px 16px; margin-bottom:15px; display:flex; justify-content:space-between; align-items:center; flex-wrap: wrap; gap:10px;">
                    <div style="color:var(--accent-red); font-size:0.85rem; font-weight:600; display:flex; align-items:center; gap:8px;">
                        <span>⚠️</span>
                        <span>${isKo ? `대기 중인 USDT 지갑 발급 요청이 ${pendingWalletCount}건 있습니다.` : `There are ${pendingWalletCount} pending USDT Wallet Requests.`}</span>
                    </div>
                    <button class="btn-primary" style="padding:6px 12px; font-size:0.75rem; background:var(--accent-red); border:none; color:white; border-radius:4px;" onclick="filterWalletRequestsOnly()">${isKo ? '요청만 보기' : 'Show Requests Only'}</button>
                </div>
                ` : ''}
                <div style="margin-bottom:15px; display:flex; gap:10px; align-items:center; background:rgba(255,255,255,0.02); padding:10px; border-radius:8px; border:1px solid var(--border-light); flex-wrap: wrap;">
                    <input type="text" id="user-search-input-users" oninput="triggerUserSearch()" placeholder="${isKo ? '이름, 이메일, 또는 TeloX ID로 실시간 검색...' : 'Live search by name, email, or TeloX ID...'}" style="flex:1; min-width:200px; padding:10px 14px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem; outline:none; transition: border-color 0.2s;">
                    <label style="display:flex; align-items:center; gap:6px; font-size:0.8rem; color:var(--text-secondary); cursor:pointer; user-select:none; white-space:nowrap; margin-right:10px;">
                        <input type="checkbox" id="wallet-request-filter" onchange="triggerUserSearch()" style="width:16px; height:16px; accent-color:var(--accent-gold); cursor:pointer;">
                        <span>${isKo ? '지갑 요청만 보기' : 'Wallet Requests Only'}</span>
                    </label>
                    <button class="btn-outline" style="padding:10px 16px; font-size:0.8rem; border-radius:6px;" onclick="document.getElementById('user-search-input-users').value=''; document.getElementById('wallet-request-filter').checked=false; triggerUserSearch();">${isKo ? '초기화' : 'Clear'}</button>
                </div>
                <div style="margin:-8px 0 8px; font-size:0.7rem; color:var(--text-secondary);">${isKo ? '최근 가입한 100명만 표시됩니다. 전체 회원을 찾으려면 검색하세요.' : 'Showing latest 100 registered members. Search to find anyone across all members.'}</div>
                <div style="overflow-x:auto;">
                <table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">
            `;
                    html += `<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">User</th><th style="padding:8px;">Status</th><th style="padding:8px;">Cash</th><th style="padding:8px;">Accumulated</th><th style="padding:8px; text-align:right;">Actions</th></tr>`;
            if (Array.isArray(data)) {
                const MAX_SHOWN = 100;
                window._allUsersSorted = data;
                data.forEach((u, idx) => {
                    const uColor = u.status === 'deleted' ? 'var(--accent-red)' : 'var(--accent-green)';
                    const frozAttr = u.is_frozen ? 'frozen' : '';
                    const hiddenByCap = idx >= MAX_SHOWN ? 'display:none;' : '';
                    html += `<tr class="user-row" data-user-idx="${idx}" style="border-bottom: 1px solid var(--border-light); ${hiddenByCap} ${u.status === 'deleted' ? 'opacity:0.6' : ''}">
                        <td style="padding:8px;">
                            <div class="user-searchable-name" style="font-weight:600;">${u.full_name || 'No Name'} <span style="font-weight:400; color:var(--accent-gold); font-size:0.75rem;">(@${u.username || 'N/A'})</span></div>
                            <div class="user-searchable-details" style="font-size:0.7rem; color:var(--text-secondary)">${u.email} | ID: ${u.telox_id} ${u.sponsor_info ? `| Sponsor: ${u.sponsor_info}` : ''}</div>
                            ${u.is_center_role ? '<span style="font-size:0.6rem; background:rgba(255,215,0,0.2); color:var(--accent-gold); padding:1px 4px; border-radius:4px; margin-right:4px;">Center Head</span>' : ''}
                            ${u.is_branch_role ? '<span style="font-size:0.6rem; background:rgba(59,130,246,0.2); color:#3b82f6; padding:1px 4px; border-radius:4px; margin-right:4px;">Branch Head</span>' : ''}
                            ${u.usdt_wallet_status === 'REQUESTED' || u.usdt_bep20_wallet_status === 'REQUESTED' ? `<span style="font-size:0.6rem; background:rgba(239,68,68,0.15); color:var(--accent-red); padding:1px 4px; border-radius:4px; border:1px solid rgba(239,68,68,0.3); font-weight:bold;">USDT Wallet Requested</span>` : ''}
                            ${u.issuance_status === 'DEPOSIT_RECEIVED' ? `<span style="font-size:0.6rem; background:rgba(34,197,94,0.15); color:var(--accent-green); padding:1px 4px; border-radius:4px; border:1px solid rgba(34,197,94,0.3); font-weight:bold;">Shortfall Received ($${fmt(u.issuance_expected_amount)})${u.issuance_deposit_tx ? ' ✓' : ''}</span>` : (u.issuance_status === 'PENDING_DEPOSIT' ? `<span style="font-size:0.6rem; background:rgba(255,183,77,0.15); color:var(--accent-gold); padding:1px 4px; border-radius:4px; border:1px solid rgba(255,183,77,0.3); font-weight:bold;">Waiting Shortfall $${fmt(u.issuance_expected_amount)}</span>` : '')}
                            ${u.is_frozen ? '<span style="font-size:0.6rem; background:rgba(100,149,237,0.15); color:#6495ed; padding:1px 4px; border-radius:4px; border:1px solid rgba(100,149,237,0.3); font-weight:bold; margin-left:4px;">🧊 FROZEN</span>' : ''}
                        </td>
                        <td style="padding:8px;"><span style="color:${uColor}; font-size:0.7rem; border:1px solid ${uColor}; padding:2px 4px; border-radius:4px;">${u.status.toUpperCase()}</span></td>
                        <td style="padding:8px;">$${fmt(u.cash_wallet)}</td>
                        <td style="padding:8px;">$${fmt(u.accumulated_income || 0)}</td>
                        <td style="padding:8px; text-align:right; white-space: nowrap;">
                            ${(u.usdt_wallet_status === 'REQUESTED' || u.usdt_bep20_wallet_status === 'REQUESTED') ? `
                                <button class="btn-primary" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; background:var(--accent-green);" onclick="approveUsdtWalletRequest('${u.id}')">${isKo ? '지갑 승인' : 'Approve Wallet'}</button>
                                <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border:1px solid var(--accent-red); color:var(--accent-red); background:rgba(239,68,68,0.05);" onclick="rejectUsdtWalletRequest('${u.id}')">${isKo ? '거절' : 'Reject'}</button>
                            ` : ''}
                            ${u.is_frozen ? `
                                <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border:1px solid #6495ed; color:#6495ed; background:rgba(100,149,237,0.05);" onclick="toggleFreezeMember('${u.id}', false)">${isKo ? '동결 해제' : 'Unfreeze'}</button>
                            ` : `
                                <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border:1px solid var(--accent-red); color:var(--accent-red); background:rgba(239,68,68,0.05);" onclick="toggleFreezeMember('${u.id}', true)">${isKo ? '동결' : 'Freeze'}</button>
                            `}
                            <button class="btn-secondary" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border:1px solid rgba(255,183,77,0.3); background:rgba(255,183,77,0.05); color:#ffb74d;" onclick="openManualPayoutModal('${u.id}')">${isKo ? '출금' : 'Payout'}</button>
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border:1px solid var(--accent-gold); color:var(--accent-gold); background:rgba(212,175,55,0.05);" onclick="impersonateUser('${u.id}')">${isKo ? '로그인 전환' : 'Impersonate'}</button>
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="editAdminUser('${u.id}')">Edit</button>
                        </td>
                    </tr>`;
                });
            }
        } else if (type === 'top_tiers') {
            const res = await api.getAdminUsers(1, 5000);
            const data = Array.isArray(res) ? res : (res.data || []);
            window.adminUsersMap = {};
            window.lastAdminUsersList = data;
            if (Array.isArray(data)) {
                data.forEach(user => {
                    window.adminUsersMap[user.id] = user;
                });
            }
            title.innerHTML = `<div style="display:flex; align-items:center; gap:15px;">
                <span>${isKo ? '센터 및 지사 관리' : 'Centers & Branches Management'}</span>
                <button class="btn-primary" style="padding: 6px 12px; font-size: 0.75rem; border-radius: 6px; font-weight:700;" onclick="openDesignateModal()">
                    ${isKo ? '➕ 신규 지정' : '➕ Designate New'}
                </button>
            </div>`;
            
            // Separate Centers and Branches
            const centers = Array.isArray(data) ? data.filter(u => u.is_center_role) : [];
            const branches = Array.isArray(data) ? data.filter(u => u.is_branch_role) : [];
            
            // Calculate totals
            let totalCenterIncome = 0;
            let totalBranchIncome = 0;
            centers.forEach(u => { totalCenterIncome += (u.total_center_bonus || 0); });
            branches.forEach(u => { totalBranchIncome += (u.total_branch_bonus || 0); });
            
            // Summary banner
            let summaryHtml = `
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:12px; margin-bottom:20px; background:rgba(255,255,255,0.02); padding:15px; border-radius:10px; border:1px solid var(--border-light);">
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '🏢 총 센터 수' : '🏢 Total Centers'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:var(--accent-gold);">${centers.length}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '🏛️ 총 지사 수' : '🏛️ Total Branches'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#3b82f6;">${branches.length}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '총 센터 누적 지급액' : 'Total Center Income Paid'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:var(--accent-gold);">$${fmt(totalCenterIncome)}</div>
                    </div>
                    <div style="text-align:center; padding:10px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '총 지사 누적 지급액' : 'Total Branch Income Paid'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#3b82f6;">$${fmt(totalBranchIncome)}</div>
                    </div>
                </div>
            `;
            
            // --- Centers Section ---
            let centersHtml = `
                <div style="margin-bottom:24px;">
                    <div style="font-size:0.9rem; font-weight:700; color:var(--accent-gold); margin-bottom:10px; padding:8px 12px; background:rgba(255,215,0,0.06); border-radius:8px; border-left:3px solid var(--accent-gold);">
                        🏢 ${isKo ? '센터 목록' : 'Centers'} (${centers.length})
                    </div>
                    <div style="overflow-x:auto;">
                    <table style="width:100%; border-collapse:collapse; font-size:0.8rem; text-align:left;">
                    <tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);">
                        <th style="padding:8px;">${isKo ? '센터 이름' : 'Center Name'}</th>
                        <th style="padding:8px;">${isKo ? '센터장' : 'Center Head'}</th>
                        <th style="padding:8px; text-align:right;">${isKo ? '누적 수익' : 'Accumulated Income'}</th>
                        <th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Actions'}</th>
                    </tr>`;
            
            if (centers.length === 0) {
                centersHtml += `<tr><td colspan="4" style="padding:15px; text-align:center; color:var(--text-secondary);">${isKo ? '등록된 센터가 없습니다.' : 'No centers registered.'}</td></tr>`;
            } else {
                centers.forEach(u => {
                    centersHtml += `<tr style="border-bottom:1px solid var(--border-light);">
                        <td style="padding:8px;">
                            <span style="font-weight:700; font-size:0.9rem; color:var(--accent-gold);">${u.center || '-'}</span>
                        </td>
                        <td style="padding:8px;">
                            <div style="font-weight:600;">${u.full_name || 'No Name'}</div>
                            <div style="font-size:0.7rem; color:var(--text-secondary)">${u.email} | ID: ${u.telox_id}</div>
                        </td>
                        <td style="padding:8px; text-align:right; font-weight:800; font-size:0.95rem; color:var(--accent-gold);">$${fmt(u.total_center_bonus || 0)}</td>
                        <td style="padding:8px; text-align:right;">
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="editAdminUser('${u.id}')">${isKo ? '편집' : 'Edit'}</button>
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; border:1px solid rgba(0,163,255,0.3); background:rgba(0,163,255,0.05);" onclick="adminGenerateUsdtWallet('${u.id}')">💳 ${isKo ? 'USDT 지갑 생성' : 'Gen USDT'}</button>
                        </td>
                    </tr>`;
                });
            }
            centersHtml += `</table></div></div>`;
            
            // --- Branches Section ---
            let branchesHtml = `
                <div>
                    <div style="font-size:0.9rem; font-weight:700; color:#3b82f6; margin-bottom:10px; padding:8px 12px; background:rgba(59,130,246,0.06); border-radius:8px; border-left:3px solid #3b82f6;">
                        🏛️ ${isKo ? '지사 목록' : 'Branches'} (${branches.length})
                    </div>
                    <div style="overflow-x:auto;">
                    <table style="width:100%; border-collapse:collapse; font-size:0.8rem; text-align:left;">
                    <tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);">
                        <th style="padding:8px;">${isKo ? '지사 이름' : 'Branch Name'}</th>
                        <th style="padding:8px;">${isKo ? '지사장' : 'Branch Head'}</th>
                        <th style="padding:8px; text-align:right;">${isKo ? '누적 수익' : 'Accumulated Income'}</th>
                        <th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Actions'}</th>
                    </tr>`;
            
            if (branches.length === 0) {
                branchesHtml += `<tr><td colspan="4" style="padding:15px; text-align:center; color:var(--text-secondary);">${isKo ? '등록된 지사가 없습니다.' : 'No branches registered.'}</td></tr>`;
            } else {
                branches.forEach(u => {
                    branchesHtml += `<tr style="border-bottom:1px solid var(--border-light);">
                        <td style="padding:8px;">
                            <span style="font-weight:700; font-size:0.9rem; color:#3b82f6;">${u.branch || '-'}</span>
                        </td>
                        <td style="padding:8px;">
                            <div style="font-weight:600;">${u.full_name || 'No Name'}</div>
                            <div style="font-size:0.7rem; color:var(--text-secondary)">${u.email} | ID: ${u.telox_id}</div>
                        </td>
                        <td style="padding:8px; text-align:right; font-weight:800; font-size:0.95rem; color:#3b82f6;">$${fmt(u.total_branch_bonus || 0)}</td>
                        <td style="padding:8px; text-align:right;">
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="editAdminUser('${u.id}')">${isKo ? '편집' : 'Edit'}</button>
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; border:1px solid rgba(0,163,255,0.3); background:rgba(0,163,255,0.05);" onclick="adminGenerateUsdtWallet('${u.id}')">💳 ${isKo ? 'USDT 지갑 생성' : 'Gen USDT'}</button>
                        </td>
                    </tr>`;
                });
            }
            branchesHtml += `</table></div></div>`;
            
            // Combine: summary + centers table + branches table (no generic table needed)
            html = summaryHtml + centersHtml + branchesHtml;
        } else if (type === 'high_rankers') {
            title.innerHTML = isKo ? '우수 직급자 관리' : 'High Ranker Management';
            const data = await api.getAdminHighRankers();
            window.adminUsersMap = {};
            if (Array.isArray(data)) {
                data.forEach(user => {
                    window.adminUsersMap[user.id] = user;
                });
                const rankWeights = {
                    '1 Star': 1,
                    '2 Star': 2,
                    '3 Star': 3,
                    'Director': 4,
                    'Master': 5,
                    'Globalist': 6
                };
                data.sort((a, b) => {
                    const wa = rankWeights[a.rank] || 0;
                    const wb = rankWeights[b.rank] || 0;
                    if (wa !== wb) {
                        return wa - wb;
                    }
                    const nameA = (a.full_name || '').trim();
                    const nameB = (b.full_name || '').trim();
                    return nameA.localeCompare(nameB, undefined, { numeric: true, sensitivity: 'base' });
                });
            }
            
            const rankCounts = {
                '1 Star': Array.isArray(data) ? data.filter(u => u.rank === '1 Star').length : 0,
                '2 Star': Array.isArray(data) ? data.filter(u => u.rank === '2 Star').length : 0,
                '3 Star': Array.isArray(data) ? data.filter(u => u.rank === '3 Star').length : 0,
                'Director': Array.isArray(data) ? data.filter(u => u.rank === 'Director').length : 0,
                'Master': Array.isArray(data) ? data.filter(u => u.rank === 'Master').length : 0,
                'Globalist': Array.isArray(data) ? data.filter(u => u.rank === 'Globalist').length : 0
            };
            
            let summaryHtml = `
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap:10px; margin-bottom:20px; background:rgba(255,255,255,0.02); padding:15px; border-radius:10px; border:1px solid var(--border-light);">
                    <div style="text-align:center; padding:12px; border-right: 1px solid var(--border-light); background:rgba(100,200,255,0.1); border-radius:8px;">
                        <div style="font-size:1.5rem; margin-bottom:4px;">🏆</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '총 우수 직급자' : 'Total High Rankers'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#64b5f6;">${Array.isArray(data) ? data.length : 0}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light); background:rgba(255,215,0,0.1); border-radius:8px;">
                        <div style="font-size:1.5rem; margin-bottom:4px;">⭐</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '1 Star' : '1 Star'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#ffd700;">${rankCounts['1 Star']}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:1.5rem; margin-bottom:4px;">⭐⭐</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '2 Star' : '2 Star'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#ffa500;">${rankCounts['2 Star']}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:1.5rem; margin-bottom:4px;">⭐⭐⭐</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '3 Star' : '3 Star'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#ff4500;">${rankCounts['3 Star']}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:1.5rem; margin-bottom:4px;">👑</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? 'Director' : 'Director'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#00bfff;">${rankCounts['Director']}</div>
                    </div>
                    <div style="text-align:center; padding:10px; border-right: 1px solid var(--border-light);">
                        <div style="font-size:1.5rem; margin-bottom:4px;">👑</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? 'Master' : 'Master'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#a78bfa;">${rankCounts['Master']}</div>
                    </div>
                    <div style="text-align:center; padding:10px;">
                        <div style="font-size:1.5rem; margin-bottom:4px;">👑</div>
                        <div style="font-size:0.7rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? 'Globalist' : 'Globalist'}</div>
                        <div style="font-size:1.2rem; font-weight:800; color:#ec4899;">${rankCounts['Globalist']}</div>
                    </div>
                </div>
            `;
            
            html = `
                ${summaryHtml}
                <div style="margin-bottom:15px; display:flex; gap:10px; align-items:center; background:rgba(255,255,255,0.02); padding:10px; border-radius:8px; border:1px solid var(--border-light);">
                    <input type="text" id="user-search-input-top-tiers" oninput="triggerUserSearch()" placeholder="${isKo ? '이름, 이메일, 또는 TeloX ID로 실시간 검색...' : 'Live search by name, email, or TeloX ID...'}" style="flex:1; padding:10px 14px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem; outline:none; transition: border-color 0.2s;">
                    <button class="btn-outline" style="padding:10px 16px; font-size:0.8rem; border-radius:6px;" onclick="document.getElementById('user-search-input-users').value=''; triggerUserSearch();">${isKo ? '초기화' : 'Clear'}</button>
                </div>
                <div style="overflow-x:auto;">
                <table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">
            `;
            
            html += `<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">${isKo ? '회원' : 'Member'}</th><th style="padding:8px;">${isKo ? '직급' : 'Rank'}</th><th style="padding:8px;">${isKo ? '달성일' : 'When Qualified'}</th><th style="padding:8px; text-align:right;">${isKo ? '총 추천인 매출' : 'Total Downline Sales'}</th><th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Actions'}</th></tr>`;
            
            if (!Array.isArray(data) || data.length === 0) {
                html += `<tr><td colspan="5" style="padding:20px; text-align:center; color:var(--text-secondary);">${isKo ? '달성된 우수 직급자가 없습니다.' : 'No high rankers qualified yet.'}</td></tr>`;
            } else {
                data.forEach(u => {
                    let bg = 'rgba(255,255,255,0.08)';
                    let color = 'white';
                    if (u.rank === '1 Star') { bg = 'rgba(255,215,0,0.15)'; color = 'var(--accent-gold)'; }
                    else if (u.rank === '2 Star') { bg = 'rgba(255,165,0,0.15)'; color = '#ffa500'; }
                    else if (u.rank === '3 Star') { bg = 'rgba(255,69,0,0.15)'; color = '#ff4500'; }
                    else if (u.rank === 'Director') { bg = 'rgba(0,191,255,0.15)'; color = '#00bfff'; }
                    else if (u.rank === 'Master') { bg = 'rgba(138,43,226,0.15)'; color = '#a78bfa'; }
                    else if (u.rank === 'Globalist') { bg = 'rgba(255,20,147,0.15)'; color = '#ec4899'; }
                    
                    let rankIcon = '';
                    const rankUpper = (u.rank || '').toUpperCase();
                    if (rankUpper.includes('1 STAR') || rankUpper.includes('1스타')) rankIcon = '⭐';
                    else if (rankUpper.includes('2 STAR') || rankUpper.includes('2스타')) rankIcon = '⭐⭐';
                    else if (rankUpper.includes('3 STAR') || rankUpper.includes('3스타')) rankIcon = '⭐⭐⭐';
                    else if (rankUpper.includes('DIRECTOR') || rankUpper.includes('MASTER') || rankUpper.includes('GLOBALIST')) rankIcon = '👑';
                    const badge = `<span style="font-weight:700; font-size:0.7rem; background:${bg}; color:${color}; padding:2px 8px; border-radius:12px; border:1px solid ${color}40; display:inline-flex; align-items:center; gap:4px; text-transform:uppercase;">${rankIcon} ${u.rank}</span>`;
                    
                    let qualDateStr = '-';
                    if (u.qualified_at) {
                        try {
                            const d = new Date(u.qualified_at);
                            const y = d.getFullYear();
                            const m = String(d.getMonth() + 1).padStart(2, '0');
                            const day = String(d.getDate()).padStart(2, '0');
                            const hh = String(d.getHours()).padStart(2, '0');
                            const min = String(d.getMinutes()).padStart(2, '0');
                            qualDateStr = `${y}-${m}-${day} ${hh}:${min}`;
                        } catch(e) {}
                    }
                    
                    html += `<tr class="user-row" style="border-bottom: 1px solid var(--border-light); ${u.status === 'deleted' ? 'opacity:0.6' : ''}">
                        <td style="padding:8px;">
                            <div class="user-searchable-name" style="font-weight:600;">${u.full_name || 'No Name'}</div>
                            <div class="user-searchable-details" style="font-size:0.7rem; color:var(--text-secondary)">${u.email} | ID: ${u.telox_id} ${u.sponsor_info ? `| Sponsor: ${u.sponsor_info}` : ''}</div>
                        </td>
                        <td style="padding:8px; vertical-align:middle;">${badge}</td>
                        <td style="padding:8px; color:var(--text-secondary);">${qualDateStr}</td>
                        <td style="padding:8px; text-align:right; font-weight:700;">$${fmt(u.downline_sales)}</td>
                        <td style="padding:8px; text-align:right; white-space: nowrap;">
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="editAdminUser('${u.id}')">${isKo ? '편집' : 'Edit'}</button>
                        </td>
                    </tr>`;
                });
            }
            html += `</table></div>`;
        } else if (type === 'sales') {
            title.textContent = isKo ? '주문 관리' : 'Order Management';
            const data = await api.getAdminOrders();
            window._adminOrdersData = data;

            // Sort: PENDING first, then by date desc
            if (Array.isArray(data)) {
                data.sort((a, b) => {
                    if (a.status === 'PENDING' && b.status !== 'PENDING') return -1;
                    if (a.status !== 'PENDING' && b.status === 'PENDING') return 1;
                    return new Date(b.created_at) - new Date(a.created_at);
                });
            }

            const pendingCount = Array.isArray(data) ? data.filter(o => o.status === 'PENDING').length : 0;
            const completedCount = Array.isArray(data) ? data.filter(o => o.status === 'COMPLETED').length : 0;
            const cancelledCount = Array.isArray(data) ? data.filter(o => o.status === 'CANCELLED').length : 0;

            html = `
                <!-- Status Filter Tabs -->
                <div style="display:flex; gap:8px; margin-bottom:15px; flex-wrap:wrap;">
                    <button class="btn-primary order-filter-btn" data-filter="ALL" onclick="filterOrders('ALL')" style="padding:6px 14px; font-size:0.75rem; border-radius:6px; background:var(--accent-blue); border:none; color:white; font-weight:700; cursor:pointer;">
                        ${isKo ? '전체' : 'All'} (${Array.isArray(data) ? data.length : 0})
                    </button>
                    <button class="btn-outline order-filter-btn" data-filter="PENDING" onclick="filterOrders('PENDING')" style="padding:6px 14px; font-size:0.75rem; border-radius:6px; border:1px solid var(--accent-gold); color:var(--accent-gold); background:rgba(255,215,0,0.05); font-weight:700; cursor:pointer;">
                        ${isKo ? '대기 중' : 'Pending'} ${pendingCount > 0 ? '<span style=\"background:var(--accent-red); color:white; font-size:0.6rem; padding:1px 5px; border-radius:8px; margin-left:4px;\">' + pendingCount + '</span>' : '(0)'}
                    </button>
                    <button class="btn-outline order-filter-btn" data-filter="COMPLETED" onclick="filterOrders('COMPLETED')" style="padding:6px 14px; font-size:0.75rem; border-radius:6px; border:1px solid var(--accent-green); color:var(--accent-green); background:rgba(16,185,129,0.05); font-weight:600; cursor:pointer;">
                        ${isKo ? '완료' : 'Completed'} (${completedCount})
                    </button>
                    <button class="btn-outline order-filter-btn" data-filter="CANCELLED" onclick="filterOrders('CANCELLED')" style="padding:6px 14px; font-size:0.75rem; border-radius:6px; border:1px solid var(--accent-red); color:var(--accent-red); background:rgba(239,68,68,0.05); font-weight:600; cursor:pointer;">
                        ${isKo ? '취소됨' : 'Cancelled'} (${cancelledCount})
                    </button>
                </div>
                <div style="overflow-x:auto;">
                <table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">
            `;
            html += '<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">User</th><th style="padding:8px;">Amount</th><th style="padding:8px;">Status</th><th style="padding:8px; text-align:right;">Actions</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(o => {
                    const statuses = ['PENDING', 'COMPLETED', 'CANCELLED', 'DELIVERED'];
                    let opts = '';
                    statuses.forEach(s => opts += `<option value="${s}" ${o.status === s ? 'selected' : ''}>${s}</option>`);
                    const isPending = o.status === 'PENDING';
                    const rowBg = isPending ? 'background:rgba(255,215,0,0.04); border-left:3px solid var(--accent-gold);' : '';
                    const statusColor = o.status === 'COMPLETED' ? 'var(--accent-green)' : o.status === 'CANCELLED' ? 'var(--accent-red)' : 'var(--accent-gold)';
                    html += `<tr class="order-row" data-status="${o.status}" style="border-bottom: 1px solid var(--border-light); ${rowBg}">
                        <td style="padding:8px;">${o.full_name || o.user_email}<div style="font-size:0.6rem; color:var(--text-secondary)">${o.user_email}<br>${new Date(o.created_at).toLocaleString()}</div></td>
                        <td style="padding:8px; font-weight:700;">$${fmt(o.total_amount)}</td>
                        <td style="padding:8px;">
                            <div style="display:flex; align-items:center; gap:6px;">
                                <select id="select-status-${o.id}" style="background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:4px; font-size:0.7rem; padding:3px 6px;">
                                    ${opts}
                                </select>
                                <button class="btn-primary" style="padding:4px 8px; font-size:0.65rem; background:var(--accent-blue);" onclick="updateOrderStatus('${o.id}', document.getElementById('select-status-${o.id}').value)">Confirm</button>
                            </div>
                        </td>
                        <td style="padding:8px; text-align:right;">
                            <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="showAdminOrderDetail('${o.id}')">Details</button>
                        </td>
                    </tr>`;
                });
            }
            html += '</table></div>';
        } else if (type === 'payout_requests') {
            title.textContent = isKo ? '출금 관리' : 'Payout Management';
            
            // Fetch both data sources
            const [payoutData, usdtData] = await Promise.all([
                api.getAdminPayoutRequests().catch(() => []),
                api.adminGetUsdtWithdrawals ? api.adminGetUsdtWithdrawals().catch(() => []) : Promise.resolve([])
            ]);
            
            // Integrated payout listing — internal and external destinations in
            // one flow. A wallet not issued by our system is external; sending
            // on-chain has the same effect either way, so no split tabs.
            const records = [];
            if (Array.isArray(payoutData)) {
                payoutData.forEach(r => records.push({
                    kind: 'payout', id: r.id,
                    name: r.user_email || 'Unknown', email: '', teloxId: r.telox_id || '',
                    amount: Number(r.amount) || 0, fee: 0,
                    toAddress: r.usdt_wallet_address || '',
                    status: String(r.status || '').toLowerCase(),
                    date: r.requested_at,
                    txHash: '', needsHash: false,
                    notes: r.notes || ''
                }));
            }
            if (Array.isArray(usdtData)) {
                usdtData.forEach(w => records.push({
                    kind: 'onchain', id: w.id,
                    name: w.full_name || 'N/A', email: w.user_email || '', teloxId: w.telox_id || '',
                    amount: Number(w.amount) || 0, fee: Number(w.fee) || 0,
                    toAddress: w.to_address || '',
                    status: String(w.status || '').toLowerCase(),
                    date: w.created_at,
                    txHash: (w.tx_hash && w.tx_hash !== 'pending_trx') ? w.tx_hash : '',
                    needsHash: w.status === 'completed' && w.tx_hash === 'pending_trx',
                    notes: ''
                }));
            }
            // PENDING first (actionable on top), then newest first
            records.sort((a, b) => {
                const aP = a.status === 'pending' ? 0 : 1;
                const bP = b.status === 'pending' ? 0 : 1;
                if (aP !== bP) return aP - bP;
                return (b.date ? new Date(b.date).getTime() : 0) - (a.date ? new Date(a.date).getTime() : 0);
            });
            const pendingTotal = records.filter(r => r.status === 'pending').length;

            html = `<div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:12px; font-size:0.75rem;">
                <span style="background:rgba(255,255,255,0.05); border:1px solid var(--border-light); padding:4px 10px; border-radius:6px;">${isKo ? '전체' : 'Total'}: <strong>${records.length}</strong></span>
                <span style="background:rgba(234,179,8,0.1); border:1px solid rgba(234,179,8,0.35); padding:4px 10px; border-radius:6px; color:var(--accent-gold);">${isKo ? '대기' : 'Pending'}: <strong>${pendingTotal}</strong></span>
                <span style="font-size:0.68rem; color:var(--text-secondary); align-self:center;">${isKo ? '내부·외부 지갑 통합 지급 목록 (TRC-20 / BEP-20)' : 'Internal + external wallets, unified listing (TRC-20 / BEP-20)'}</span>
            </div>
            <table style="width:100%; border-collapse:collapse; font-size:0.8rem;">`;
            html += '<tr style="border-bottom:1px solid var(--border-light);color:var(--text-secondary);">'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '회원' : 'Member') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '금액' : 'Amount') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '네트워크' : 'Network') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '지급 주소' : 'Destination') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '상태' : 'Status') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '요청 일시' : 'Requested') + '</th>'
                + '<th style="padding:8px;text-align:left;">' + (isKo ? '온체인 해시 / 지급 방법' : 'TX Hash / Method') + '</th>'
                + '<th style="padding:8px;text-align:right;">' + (isKo ? '작업' : 'Actions') + '</th></tr>';
            if (records.length > 0) {
                records.forEach(r => {
                    const statusColor = r.status === 'pending' ? 'var(--accent-gold)'
                        : (r.status === 'paid' || r.status === 'completed') ? 'var(--accent-green)'
                        : (r.status === 'rejected' || r.status === 'failed') ? 'var(--accent-red)' : 'var(--text-secondary)';
                    const isBep20 = (r.toAddress || '').indexOf('0x') === 0;
                    const netBadge = !r.toAddress
                        ? '<span style="color:var(--accent-red); font-size:0.65rem;">⚠️ ' + (isKo ? '주소 없음' : 'No address') + '</span>'
                        : '<span style="font-size:0.62rem; font-weight:700; padding:2px 7px; border-radius:10px; white-space:nowrap;' + (isBep20 ? 'background:rgba(240,185,11,0.15); color:#F0B90B; border:1px solid rgba(240,185,11,0.4);' : 'background:rgba(199,139,74,0.15); color:#c78b4a; border:1px solid rgba(199,139,74,0.4);') + '">' + (isBep20 ? 'BEP-20' : 'TRC-20') + '</span>';
                    const explorerUrl = r.txHash ? (isBep20 ? 'https://bscscan.com/tx/' + r.txHash : 'https://tronscan.org/#/transaction/' + r.txHash) : '';
                    const shortHash = r.txHash ? r.txHash.slice(0, 10) + '…' + r.txHash.slice(-6) : '';
                    const requestedAt = r.date ? new Date(r.date).toLocaleString() : '-';

                    let actionsHtml = '';
                    if (r.status === 'pending' && r.kind === 'payout') {
                        actionsHtml += '<button class="btn-primary" style="padding:4px 8px;font-size:0.7rem;background:var(--accent-green);margin-right:4px;" onclick="handlePayoutAction(\'' + r.id + '\',\'PAID\')">Approve</button>';
                        actionsHtml += '<button class="btn-outline" style="padding:4px 8px;font-size:0.7rem;color:var(--accent-red);border-color:var(--accent-red);" onclick="handlePayoutAction(\'' + r.id + '\',\'REJECTED\')">Reject</button>';
                    } else if (r.status === 'pending' && r.kind === 'onchain') {
                        actionsHtml += '<button class="btn-primary" style="padding:4px 8px;font-size:0.7rem;margin-right:4px;" onclick="adminProcessUsdtWithdrawal(\'' + r.id + '\',\'approve\')">Approve</button>';
                        actionsHtml += '<button class="btn-outline" style="padding:4px 8px;font-size:0.7rem;border:1px solid var(--accent-red);color:var(--accent-red);" onclick="adminProcessUsdtWithdrawal(\'' + r.id + '\',\'reject\')">Reject</button>';
                    } else if (r.needsHash) {
                        actionsHtml += '<button class="btn-primary" style="padding:4px 8px;font-size:0.7rem;background:var(--accent-gold);border:none;color:white;" onclick="adminSetWithdrawalHash(\'' + r.id + '\')">' + (isKo ? '해시 등록' : 'Set Hash') + '</button>';
                    }

                    html += '<tr style="border-bottom:1px solid rgba(255,255,255,0.04);">'
                        + '<td style="padding:8px;"><div style="font-weight:600;">' + r.name + '</div>'
                        + '<div style="font-size:0.65rem;color:var(--text-secondary);">' + [r.email, r.teloxId ? 'ID: ' + r.teloxId : ''].filter(Boolean).join(' | ') + '</div>'
                        + (r.notes ? '<div style="font-size:0.6rem;color:var(--accent-gold);margin-top:4px;">📝 ' + r.notes + '</div>' : '') + '</td>'
                        + '<td style="padding:8px;font-weight:700;">$' + fmt(r.amount)
                        + (r.kind === 'onchain' ? '<div style="font-size:0.65rem;color:var(--text-secondary);font-weight:400;">+' + r.fee.toFixed(2) + ' fee · $' + (r.amount + r.fee).toFixed(2) + ' ' + (isKo ? '총액' : 'gross') + '</div>' : '') + '</td>'
                        + '<td style="padding:8px;">' + netBadge + '</td>'
                        + '<td style="padding:8px;max-width:170px;"><div style="display:flex;align-items:center;gap:6px;">'
                        + '<span style="font-family:monospace;font-size:0.66rem;word-break:break-all;" title="' + (r.toAddress || '') + '">' + (r.toAddress || '—') + '</span>'
                        + (r.toAddress ? '<button class="icon-btn" style="padding:2px 6px;font-size:0.6rem;cursor:pointer;" onclick="copyText(\'' + r.toAddress + '\')">📋</button>' : '')
                        + '</div></td>'
                        + '<td style="padding:8px;"><span style="color:' + statusColor + ';font-size:0.7rem;font-weight:700;text-transform:uppercase;white-space:nowrap;">' + r.status + '</span>'
                        + (r.needsHash ? ' <span style="background:var(--accent-red); color:white; font-size:0.6rem; padding:2px 6px; border-radius:4px; font-weight:700; display:inline-block; margin-top:2px;">TRX FUEL NEEDED</span>' : '') + '</td>'
                        + '<td style="padding:8px;font-size:0.7rem;color:var(--text-secondary);white-space:nowrap;">' + requestedAt + '</td>'
                        + '<td style="padding:8px;font-size:0.7rem;">' + (r.txHash
                            ? '<a href="' + explorerUrl + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue);font-weight:600;text-decoration:none;font-family:monospace;" title="' + r.txHash + '">🔍 ' + shortHash + '</a>'
                            : (r.kind === 'payout'
                                ? '<span style="background:rgba(255,255,255,0.05); border:1px solid var(--border-light); padding:2px 7px; border-radius:10px; font-size:0.62rem; font-weight:700; white-space:nowrap;" title="' + (isKo ? '오프라인 현금 지급 — 관리자 승인 필요' : 'Paid by us in cash, offline — requires admin approval') + '">💵 ' + (isKo ? '현금 오프라인' : 'Cash/Offline') + '</span>'
                                : (r.needsHash
                                    ? '<span style="font-size:0.65rem; color:var(--accent-red); font-weight:700;">⛽ TRX FUEL</span>'
                                    : '<span style="font-size:0.65rem; color:var(--text-secondary); white-space:nowrap;">⛓️ ' + (isKo ? '온체인 대기' : 'On-chain pending') + '</span>'))) + '</td>'
                        + '<td style="padding:8px;text-align:right;white-space:nowrap;">' + (actionsHtml || '<span style="color:var(--text-secondary);">—</span>') + '</td>'
                        + '</tr>';
                });
            } else {
                html += '<tr><td colspan="8" style="padding:20px; text-align:center; color:var(--text-secondary);">' + (isKo ? '출금 요청이 없습니다.' : 'No payout requests.') + '</td></tr>';
            }
            html += '</table>';
        } else if (type === 'usdt_transactions') {
            title.textContent = isKo ? 'USDT 거래 내역' : 'USDT Transactions History';
            // Show modal immediately with loading state before the 10-15s on-chain sync
            // NOTE: must write the spinner INTO #admin-list-content (NOT replace
            // modal-container) — replacing the container destroys the captured
            // `content`/`title` nodes, so the later `content.innerHTML = html`
            // renders into a detached tree and the modal hangs on the spinner.
            (function(){
                if(!document.getElementById('usdt-spin-style')){ var st=document.createElement('style'); st.id='usdt-spin-style'; st.textContent='@keyframes usdt-spin{to{transform:rotate(360deg)}}'; document.head.appendChild(st); }
                var tgt=document.getElementById('admin-list-content');
                if(!tgt) return;
                tgt.innerHTML='<div style="text-align:center; padding:48px 20px;"><div style="display:inline-block; width:42px; height:42px; border:4px solid rgba(199,139,74,0.2); border-top-color:#c78b4a; border-radius:50%; animation:usdt-spin 0.85s linear infinite; margin-bottom:16px;"></div>'
                    +'<div style="color:var(--text-primary); font-size:0.95rem; font-weight:600;">'+(isKo ? '온체인 데이터를 동기화 중입니다...' : 'Syncing on-chain data...')+'</div>'
                    +'<div style="color:var(--text-secondary); font-size:0.8rem; margin-top:8px;">'+(isKo ? 'TRC-20 + BEP-20 거래 내역을 불러오는 중입니다.' : 'Loading TRC-20 + BEP-20 transactions.')+'</div></div>';
            })();
            window._setUsdtTxSyncTime = function(){
                var el = document.getElementById('usdt-tx-last-sync');
                if (el) el.textContent = (isKo ? '\ub9c8\uc9c0\ub9c9 \ub3d9\uae30\ud654' : 'Last synced') + ': ' + new Date().toLocaleTimeString() + (isKo ? '' : ' \u00b7 auto-refresh 15s');
            };
            // Auto-refresh every 15s while this view is open
            window._usdtTxPolling = true;
            if (window._usdtTxPollTimer) clearInterval(window._usdtTxPollTimer);
            window._usdtTxPollTimer = setInterval(async () => {
                const modalEl = document.getElementById('modal-container');
                if (!window._usdtTxPolling || !document.getElementById('usdt-tx-tbody') || (modalEl && modalEl.classList.contains('hidden'))) {
                    clearInterval(window._usdtTxPollTimer);
                    window._usdtTxPollTimer = null;
                    window._usdtTxPolling = false;
                    return;
                }
                try {
                    const fresh = await api.adminGetUsdtTransactions();
                    const prevCount = (window._usdtTxData || []).length;
                    const nowArr = Array.isArray(fresh) ? fresh : [];
                    const newCount = nowArr.length;
                    window._usdtTxData = nowArr;
                    window._usdtTxFilter = window._usdtTxFilter || 'all';
                    renderUsdtTxRows(window._usdtTxFilter);
                    if (window._setUsdtTxSyncTime) window._setUsdtTxSyncTime();
                    if (newCount > prevCount) {
                        showToast(isKo ? `새 USDT 거래 ${newCount - prevCount}건이 동기화되었습니다.` : `${newCount - prevCount} new USDT transactions synced`, 'info');
                    }
                } catch (e) { /* keep view alive on transient errors */ }
            }, 15000);
            const data = await api.adminGetUsdtTransactions();
            window._usdtTxData = Array.isArray(data) ? data : [];
            window._usdtTxFilter = 'all';
            window._usdtTxNetFilter = 'net-all';
            // Filter tabs: All / Payout / Withdrawal / Deposit
            const tabsHtml = `<div id="usdt-tx-tabs" style="display:flex; gap:8px; margin-bottom:12px; flex-wrap:wrap;">
                ${[['all', isKo ? '전체' : 'All'], ['pending', isKo ? '⏳ 입금 대기' : '⏳ Pending Match'], ['external_wallet', isKo ? '💳 외부 지갑' : '💳 External Wallet'], ['payout', isKo ? '회원 지갑 지급' : 'Payout to Member'], ['withdrawal', isKo ? '외부 출금' : 'Withdraw to External'], ['external_transfer', isKo ? '회사 외부 송금' : 'Corp External'], ['deposit', isKo ? '입금' : 'Deposit']].map(([f, lb]) => `<button class="usdt-tx-tab" data-filter="${f}" onclick="filterUsdtTx('${f}')" style="padding:6px 14px; font-size:0.75rem; border:1px solid var(--border-light); border-radius:6px; cursor:pointer; background:${f === 'all' ? 'var(--accent-gold)' : 'var(--bg-tertiary)'}; color:${f === 'all' ? 'black' : 'var(--text-secondary)'}; font-weight:${f === 'all' ? '800' : '600'};">${lb}</button>`).join('')}
            </div>
            <div style="display:flex; gap:8px; margin-bottom:12px; flex-wrap:wrap;">
                ${[['net-all', isKo ? '🔄 전체 네트워크' : '🔄 All Networks'], ['net-trc20', '🟥 TRC-20'], ['net-bep20', '🟨 BEP-20']].map(([f, lb]) => `<button class="usdt-tx-net-tab" data-net="${f}" onclick="filterUsdtTxNet('${f}')" style="padding:5px 12px; font-size:0.7rem; border:1px solid var(--border-light); border-radius:6px; cursor:pointer; background:${f === 'net-all' ? 'var(--accent-gold)' : 'var(--bg-tertiary)'}; color:${f === 'net-all' ? 'black' : 'var(--text-secondary)'}; font-weight:${f === 'net-all' ? '800' : '600'};">${lb}</button>`).join('')}
            </div>`;
            html = '<div id="usdt-tx-pending-banner" style="display:none; font-size:0.78rem; background:rgba(199,139,74,0.12); border:1px solid rgba(199,139,74,0.4); color:var(--accent-gold); padding:8px 12px; border-radius:8px; margin-bottom:10px;"></div><div id="usdt-tx-last-sync" style="font-size:0.65rem; color:var(--text-secondary); margin-bottom:8px;"></div>' + tabsHtml + html;
            setTimeout(function(){ if (window._setUsdtTxSyncTime) window._setUsdtTxSyncTime(); }, 0);
            // Pending wallet issuance section (external $110 payment verification)
            try {
                const issReqs = await apiCall('/api/admin/wallet-issuance-requests');
                const activeReqs = Array.isArray(issReqs) ? issReqs.filter(r => r.status === 'PENDING_DEPOSIT' || r.status === 'DEPOSIT_RECEIVED') : [];
                if (activeReqs.length > 0) {
                    const issHtml = `
                        <div style="background:rgba(255,183,77,0.06); border:1px solid rgba(255,183,77,0.25); border-radius:8px; padding:14px 16px; margin-bottom:15px;">
                            <div style="font-weight:700; color:var(--accent-gold); font-size:0.85rem; margin-bottom:10px; display:flex; align-items:center; gap:8px;">
                                <span>💳</span> ${isKo ? `대기 중인 USDT 지갑 발급 요청 (${activeReqs.length}건)` : `Pending USDT Wallet Issuance Requests (${activeReqs.length})`}
                            </div>
                            ${activeReqs.map(r => {
                                const rn = r.network || 'TRC-20';
                                const rBep20 = rn === 'BEP-20';
                                const corpAddr = r.corporate_wallet_address || (rBep20 ? '0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c' : 'TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE');
                                const corpExplorer = rBep20 ? `https://bscscan.com/address/${corpAddr}` : `https://tronscan.org/#/address/${corpAddr}`;
                                return `
                                <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.05);">
                                    <div style="font-size:0.8rem;">
                                        <strong>${r.full_name || 'Member'}</strong> <span style="color:var(--text-secondary); font-size:0.7rem;">${r.user_email} | ${r.telox_id}</span>
                                        <span style="font-size:0.62rem; font-weight:700; padding:2px 7px; border-radius:10px; margin-left:6px; background:${rBep20 ? 'rgba(240,185,11,0.15)' : 'rgba(199,139,74,0.15)'}; color:${rBep20 ? '#F0B90B' : '#c78b4a'}; border:1px solid ${rBep20 ? 'rgba(240,185,11,0.4)' : 'rgba(199,139,74,0.4)'};">${rn}</span>
                                        <div style="font-size:0.7rem; color:var(--text-secondary);">
                                            ${isKo ? '보낸 주소' : 'From'}: <span style="font-family:monospace;">${r.external_from_address || '-'}</span> | ${isKo ? '부족분(외부 입금)' : 'Shortfall'}: <strong>$${r.expected_amount.toFixed(2)}</strong> → $$

{(r.credited_amount||50).toFixed(2)} ${isKo ? 'USDT 충전금' : 'USDT credit'} + $${(r.gas_amount||50).toFixed(2)} ${isKo ? '가스' : 'gas'} + $${(r.fee_amount||10).toFixed(2)} ${isKo ? '수수료' : 'fee'} (총 $110.00)
                                        </div>
                                        ${r.deposit_tx_hash ? `
                                        <div style="font-size:0.7rem; color:var(--accent-green); margin-top:4px;">
                                            TX: <span style="font-family:monospace;">${r.deposit_tx_hash.slice(0,16)}</span>
                                            <a href="${r.explorer_url || (rBep20 ? 'https://bscscan.com' : 'https://tronscan.org')}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:600; text-decoration:none; margin-left:6px;">🔍 ${rBep20 ? 'BscScan에서 확인' : 'TronScan에서 확인'}</a>
                                        </div>` : ''}
                                        <div style="font-size:0.68rem; color:var(--text-secondary); margin-top:4px;">
                                            ${isKo ? '회사 지갑' : 'Corporate wallet'}: <span style="font-family:monospace;">${corpAddr}</span>
                                            <a href="${corpExplorer}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:600; text-decoration:none; margin-left:6px;">🔍</a>
                                        </div>
                                    </div>
                                    <div style="display:flex; align-items:center; gap:10px;">
                                        <span style="font-size:0.7rem; font-weight:700; color:${r.status === 'DEPOSIT_RECEIVED' ? 'var(--accent-green)' : 'var(--accent-gold)'};">
                                            ${r.status === 'DEPOSIT_RECEIVED' ? `✅ ${isKo ? '입금 확인됨' : 'Deposit Received'}` : `⏳ ${isKo ? '입금 대기 중' : 'Awaiting Deposit'}`}
                                        </span>
                                        <button class="btn-primary" style="padding:5px 12px; font-size:0.72rem; background:${r.status === 'DEPOSIT_RECEIVED' ? 'var(--accent-green)' : 'var(--bg-tertiary)'}; border:1px solid ${r.status === 'DEPOSIT_RECEIVED' ? 'var(--accent-green)' : 'var(--border-light)'}; color:white; border-radius:5px; ${r.status === 'DEPOSIT_RECEIVED' ? 'cursor:pointer;' : 'cursor:not-allowed; opacity:0.6;'}" onclick="${r.status === 'DEPOSIT_RECEIVED' ? ("approveUsdtWalletRequest('" + r.member_id + "')") : "showToast((window.state && state.currentLang === 'ko') ? '입금이 확인된 후 발급할 수 있습니다.' : 'Deposit must be verified before issuing.')"}">${isKo ? '검토 및 발급' : 'Verify & Issue'}</button>
                                        <button class="btn-outline" style="padding:5px 12px; font-size:0.72rem; border:1px solid var(--accent-red); color:var(--accent-red); border-radius:5px; cursor:pointer;" onclick="rejectUsdtWalletRequest('${r.member_id}')">${isKo ? '거절' : 'Reject'}</button>
                                    </div>
                                </div>`;
                            }).join('')}
                        </div>`;
                    html = issHtml + html;
                }
            } catch (e) { /* issuance section is optional */ }
            html += `<thead><tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);">
                <th style="padding:8px;">${isKo ? '일시' : 'Date'}</th>
                <th style="padding:8px;">${isKo ? '회원' : 'Member'}</th>
                <th style="padding:8px;">${isKo ? '구분' : 'Type'}</th>
                <th style="padding:8px;">${isKo ? '트랜잭션 해시 / 주소' : 'TX Hash / Address'}</th>
                <th style="padding:8px;">${isKo ? '상세 설명' : 'Description'}</th>
                <th style="padding:8px;">${isKo ? '금액' : 'Amount'}</th>
                <th style="padding:8px;">${isKo ? '플랫폼 수수료' : 'Platform Fee'}</th>
                <th style="padding:8px;">${isKo ? '온체인 가스' : 'On-Chain Gas'}</th>
                <th style="padding:8px;">${isKo ? '상태' : 'Status'}</th>
            </tr></thead><tbody id="usdt-tx-tbody"></tbody>`;
        } else if (type === 'suppliers') {
            title.textContent = isKo ? '공급망 (공급사 배분)' : 'Supply Chain (Supplier Allocation)';
            const data = await apiCall('/api/admin/suppliers');
            const prods = Array.isArray(data.products) ? data.products : [];
            const supps = Array.isArray(data.suppliers) ? data.suppliers : [];
            const productChecks = prods.map(p => `
                <label style="display:flex; align-items:center; gap:6px; font-size:0.75rem; color:var(--text-primary); cursor:pointer;">
                    <input type="checkbox" class="sup-prod-check" value="${p.id}" style="accent-color:var(--accent-gold);"> ${p.name_en || ('Product ' + p.id)} ($${p.price})
                </label>
            `).join('');
            const now = Date.now();
            html = `
                <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:12px; margin-bottom:18px;">
                    <div style="background:rgba(34,197,94,0.06); border:1px solid rgba(34,197,94,0.2); border-radius:10px; padding:14px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">${isKo ? '공급사 수' : 'Suppliers'}</div>
                        <div style="font-size:1.3rem; font-weight:800; margin-top:4px;">${supps.length}</div>
                    </div>
                    <div style="background:rgba(255,183,77,0.06); border:1px solid rgba(255,183,77,0.25); border-radius:10px; padding:14px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">${isKo ? '등록 제품' : 'Products'}</div>
                        <div style="font-size:1.3rem; font-weight:800; color:var(--accent-gold); margin-top:4px;">${prods.length}</div>
                    </div>
                    <div style="background:rgba(100,149,237,0.06); border:1px solid rgba(100,149,237,0.2); border-radius:10px; padding:14px;">
                        <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">${isKo ? '유효 코드' : 'Active Codes'}</div>
                        <div style="font-size:1.3rem; font-weight:800; margin-top:4px;">${supps.filter(s => s.temp_code && s.temp_code_expires && new Date(s.temp_code_expires).getTime() > now).length}</div>
                    </div>
                </div>
                <div style="background:rgba(255,183,77,0.05); border:1px solid rgba(255,183,77,0.2); border-radius:8px; padding:14px 16px; margin-bottom:15px;">
                    <div style="font-weight:700; color:var(--accent-gold); font-size:0.8rem; margin-bottom:8px;">${isKo ? '➕ 공급사 추가' : '➕ Add Supplier'}</div>
                    <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
                        <input type="text" id="sup-company" placeholder="${isKo ? '회사명' : 'Company Name'}" style="flex:1; min-width:140px; padding:9px 10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-secondary); color:white; font-size:0.8rem; outline:none;">
                        <input type="number" id="sup-pct" placeholder="${isKo ? '배분 %' : 'Allocation %'}" value="25" style="width:100px; padding:9px 10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-secondary); color:white; font-size:0.8rem; outline:none;">
                    </div>
                    <div style="margin-bottom:8px; display:flex; gap:14px; flex-wrap:wrap;">${productChecks}</div>
                    <button class="btn-primary" style="padding:9px 18px; background:var(--accent-gold); border:none; color:#000; font-weight:700; border-radius:6px; cursor:pointer;" onclick="addAdminSupplier()">${isKo ? '공급사 생성' : 'Create Supplier'}</button>
                </div>
                <table style="width:100%; border-collapse:collapse; font-size:0.8rem;">
                    <tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);">
                        <th style="padding:8px; text-align:left;">${isKo ? '회사명' : 'Company'}</th>
                        <th style="padding:8px; text-align:left;">${isKo ? '배분' : 'Alloc %'}</th>
                        <th style="padding:8px; text-align:left;">${isKo ? '제품' : 'Products'}</th>
                        <th style="padding:8px; text-align:left;">${isKo ? '인증 코드' : 'Auth Code'}</th>
                        <th style="padding:8px; text-align:left;">${isKo ? '상태' : 'Status'}</th>
                        <th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Action'}</th>
                    </tr>
                    ${supps.map(s => {
                        const codeValid = s.temp_code && s.temp_code_expires && new Date(s.temp_code_expires).getTime() > now;
                        return `
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);">
                            <td style="padding:8px; font-weight:600;">${s.company_name || s.username}</td>
                            <td style="padding:8px; color:var(--accent-gold); font-weight:700;">${s.allocation_pct}%</td>
                            <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary); max-width:160px;">${prods.filter(p => (s.product_ids || []).includes(p.id)).map(p => p.name_en).join(', ') || '-'}</td>
                            <td style="padding:8px; font-size:0.7rem;">${codeValid ? `<span style="font-family:monospace; font-weight:700; letter-spacing:1px; color:var(--accent-green);">${s.temp_code}</span> <span style="color:var(--text-secondary);">(${(Math.max(0, new Date(s.temp_code_expires).getTime() - now) / 60000).toFixed(0)}m)</span>` : `<span style="color:var(--text-secondary);">${isKo ? '없음' : 'None'}</span>`}</td>
                            <td style="padding:8px;"><span style="font-size:0.68rem; font-weight:700; color:${s.is_active ? 'var(--accent-green)' : 'var(--accent-red)'}; border:1px solid ${s.is_active ? 'rgba(34,197,94,0.3)' : 'rgba(239,68,68,0.3)'}; padding:2px 8px; border-radius:4px;">${s.is_active ? (isKo ? '활성' : 'Active') : (isKo ? '비활성' : 'Inactive')}</span></td>
                            <td style="padding:8px; text-align:right; white-space:nowrap;">
                                <button class="btn-primary" style="padding:4px 10px; font-size:0.7rem; background:var(--accent-gold); border:none; color:#000; border-radius:5px; margin-right:4px;" onclick="genSupplierCode('${s.id}')">🔑 ${isKo ? '코드 발급' : 'Auth Code'}</button>
                                <button class="btn-outline" style="padding:4px 10px; font-size:0.7rem; border:1px solid var(--border-light); margin-right:4px;" onclick="copySupplierLink('${s.id}', '${s.secure_link || ''}')">🔗 ${isKo ? '링크' : 'Link'}</button>
                                <button class="btn-outline" style="padding:4px 10px; font-size:0.7rem; border:1px solid var(--border-light); margin-right:4px;" onclick="editAdminSupplier('${s.id}')">${isKo ? '편집' : 'Edit'}</button>
                                <button class="btn-outline" style="padding:4px 10px; font-size:0.7rem; border:1px solid ${s.is_active ? 'var(--accent-red)' : 'var(--accent-green)'}; color:${s.is_active ? 'var(--accent-red)' : 'var(--accent-green)'};" onclick="toggleAdminSupplier('${s.id}', ${s.is_active ? 'false' : 'true'})">${s.is_active ? (isKo ? '비활성' : 'Off') : (isKo ? '활성' : 'On')}</button>
                            </td>
                        </tr>`;
                    }).join('')}
                </table>
                <div style="margin-top:14px; font-size:0.7rem; color:var(--text-secondary); line-height:1.6;">
                    💡 ${isKo ? '공급사에게 보안 링크와 임시 인증 코드를 보내세요. 공급사는 링크를 열고 코드를 입력해 자신의 제품 매출과 배분액만 확인할 수 있습니다.' : 'Send each supplier their secure link + a temporary auth code. They open the link and enter the code to view their product sales and allocation (no login needed).'}
                </div>`;
        } else if (type === 'all_transactions') {
            title.textContent = 'All Transactions (Deep Audit)';
            const data = await api.getAdminTransactions('ALL');
            html += '<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">Member</th><th style="padding:8px;">Type</th><th style="padding:8px;">Description</th><th style="padding:8px;">Amount</th><th style="padding:8px;">Date</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(tx => {
                    const isCoin = tx.currency === 'COIN' || tx.tx_type === 'COIN_AIRDROP';
                    const amtStr = isCoin ? fmt(tx.amount, 2) + ' Coins' : '$' + fmt(tx.amount);
                    const amtColor = tx.tx_type === 'PAYOUT' ? 'var(--accent-red)' : (isCoin ? 'var(--accent-gold)' : 'var(--accent-green)');
                    html += `<tr style="border-bottom: 1px solid var(--border-light);">
                        <td style="padding:8px;"><div style="font-weight:600;font-size:0.8rem;">${tx.member_name || ''}</div><div style="font-size:0.65rem;color:var(--text-secondary)">${tx.member_email}</div></td>
                        <td style="padding:8px;"><span style="font-size:0.65rem;background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">${tx.tx_type}</span></td>
                        <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary); max-width:300px; overflow:hidden; text-overflow:ellipsis;" title="${tx.description || ''}">${tx.description || ''}</td>
                        <td style="padding:8px; color:${amtColor}; font-weight:600;">${amtStr}</td>
                        <td style="padding:8px; font-size:0.65rem; color:var(--text-secondary);">${tx.created_at ? new Date(tx.created_at).toLocaleString() : ''}</td>
                    </tr>`;
                });
            }
        } else if (type === 'dividends' || type === 'coin_airdrop') {
            if (type === 'coin_airdrop') {
                title.textContent = 'TeloX Coin Airdrop Journal';
                // Show summary header first
                try {
                    const summary = await api.getCoinAirdropSummary();
                    html = `<div style="background:linear-gradient(135deg,rgba(255,215,0,0.08),rgba(0,0,0,0));border:1px solid rgba(255,215,0,0.15);border-radius:12px;padding:20px;margin-bottom:20px;">
                        <div style="font-size:0.7rem;color:var(--text-secondary);text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;">Coin Distribution Summary (Public Offering Accounting Journal)</div>
                        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:15px;">
                            <div><div style="font-size:0.7rem;color:var(--text-secondary);">Total Coins Distributed</div><div style="font-size:1.5rem;font-weight:800;color:var(--accent-gold);">${fmt(summary.total_coins_distributed, 2)}</div></div>
                            <div><div style="font-size:0.7rem;color:var(--text-secondary);">Airdrop Events</div><div style="font-size:1.5rem;font-weight:800;">${summary.total_airdrop_events}</div></div>
                            <div><div style="font-size:0.7rem;color:var(--text-secondary);">Coin Holders</div><div style="font-size:1.5rem;font-weight:800;">${summary.total_holders}</div></div>
                        </div>
                    </div>
                    
                    <!-- Airdrop Form -->
                    <div style="background:rgba(255,215,0,0.03); border:1px dashed rgba(255,215,0,0.3); border-radius:12px; padding:15px; margin-bottom:20px;">
                        <div style="font-size:0.85rem; font-weight:700; color:var(--accent-gold); margin-bottom:12px; display:flex; align-items:center; gap:6px;">
                        </div>
                        <div style="display:flex; align-items:center; gap:14px; margin-bottom:12px; padding:8px 12px; background:rgba(0,0,0,0.2); border-radius:6px;">
                            <label style="display:flex; align-items:center; gap:6px; font-size:0.75rem; color:var(--text-primary); cursor:pointer;">
                                <input type="radio" name="airdrop-target" value="single" id="airdrop-target-single" checked onchange="toggleAirdropTarget()">
                                ${isKo ? '단일 회원' : 'Single Member'}
                            </label>
                            <label style="display:flex; align-items:center; gap:6px; font-size:0.75rem; color:var(--text-primary); cursor:pointer; font-weight:700; color:var(--accent-gold);">
                                <input type="radio" name="airdrop-target" value="all" id="airdrop-target-all" onchange="toggleAirdropTarget()">
                                🪙 ${isKo ? '전체 회원 (10분 에어드랍 이벤트)' : 'All Members (10-min Airdrop Event)'}
                            </label>
                        </div>
                        <div style="display:grid; grid-template-columns: 2fr 1.2fr 2fr auto; gap:10px; align-items:end;">
                            <div id="airdrop-email-wrap">
                                <label style="font-size:0.65rem; color:var(--text-secondary); display:block; margin-bottom:4px;">${isKo ? '수신자 이메일' : 'Recipient Email'}</label>
                                <input type="email" id="airdrop-email" placeholder="member@email.com" style="width:100%; padding:8px 12px; background:var(--bg-tertiary); border:1px solid rgba(255,255,255,0.08); border-radius:6px; color:white; font-size:0.8rem; height:36px; box-sizing:border-box;">
                            </div>
                            <div id="airdrop-conductor-wrap" style="display:none;">
                                <label style="font-size:0.65rem; color:var(--text-secondary); display:block; margin-bottom:4px;">${isKo ? '진행자 (컨덕터) 이메일' : 'Conductor (member) Email'}</label>
                                <input type="email" id="airdrop-conductor" placeholder="conductor@member.com" style="width:100%; padding:8px 12px; background:var(--bg-tertiary); border:1px solid rgba(255,255,255,0.08); border-radius:6px; color:white; font-size:0.8rem; height:36px; box-sizing:border-box;">
                            </div>
                            <div>
                                <label style="font-size:0.65rem; color:var(--text-secondary); display:block; margin-bottom:4px;">${isKo ? '코인 수량 (1인당)' : 'Coin Amount (per member)'}</label>
                                <input type="number" id="airdrop-amount" placeholder="100" required min="0.01" step="any" style="width:100%; padding:8px 12px; background:var(--bg-tertiary); border:1px solid rgba(255,255,255,0.08); border-radius:6px; color:white; font-size:0.8rem; height:36px; box-sizing:border-box;">
                            </div>
                            <div>
                                <label style="font-size:0.65rem; color:var(--text-secondary); display:block; margin-bottom:4px;">${isKo ? '메모 / 사유' : 'Memo / Description'}</label>
                                <input type="text" id="airdrop-desc" placeholder="${isKo ? 'TeloX 코인 에어드랍 이벤트' : 'TeloX Coin Airdrop Event'}" style="width:100%; padding:8px 12px; background:var(--bg-tertiary); border:1px solid rgba(255,255,255,0.08); border-radius:6px; color:white; font-size:0.8rem; height:36px; box-sizing:border-box;">
                            </div>
                            <div>
                                <button id="airdrop-submit-btn" class="btn-primary" onclick="executeAdminAirdrop()" style="height:36px; padding:0 15px; font-size:0.75rem; font-weight:700; white-space:nowrap; background:var(--accent-gold); color:black; border:none; border-radius:6px; cursor:pointer;">
                                    ${isKo ? '에어드랍 실행' : 'Airdrop Now'}
                                </button>
                            </div>
                        </div>
                        <div id="airdrop-event-info" style="display:none; margin-top:10px; padding:8px 12px; background:rgba(255,165,0,0.1); border:1px solid rgba(255,165,0,0.3); border-radius:6px; font-size:0.7rem; color:var(--accent-gold);">
                            ⏱️ ${isKo ? '진행자(컨덕터)에게 인증 코드가 시스템 메시지로 전송됩니다. 진행자가 자격이 되는 회원에게 오프라인으로 안내하면, 회원은 10분 이내에 코드를 입력하여 코인을 수령할 수 있습니다.' : 'An auth code is sent to the conductor via system message. The conductor notifies qualified members off-line, and members must enter the code to claim within 10 minutes.'}
                        </div>
                    </div>

                    <!-- Active Events List -->
                    ${(summary.active_events && summary.active_events.length > 0) ? `
                    <div style="background:rgba(255,165,0,0.05); border:1px solid rgba(255,165,0,0.25); border-radius:12px; padding:15px; margin-bottom:20px;">
                        <div style="font-size:0.85rem; font-weight:700; color:var(--accent-gold); margin-bottom:12px; display:flex; align-items:center; gap:6px;">
                            <span>⏱️</span> ${isKo ? '진행 중인 에어드랍 이벤트' : 'Active Airdrop Events'}
                        </div>
                        ${summary.active_events.map(e => `
                            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background:rgba(0,0,0,0.2); border-radius:6px; margin-bottom:6px; font-size:0.75rem;">
                                <div>
                                    <div style="font-weight:700; color:var(--text-primary);">${e.description || 'Airdrop Event'}</div>
                                    <div style="color:var(--text-secondary); font-size:0.65rem;">${e.amount_per_member} coins/member · ${e.claim_count} claimed · expires ${new Date(e.expires_at).toLocaleTimeString()}</div>
                                </div>
                                <div style="font-weight:700; color:var(--accent-gold);" id="airdrop-countdown-${e.event_id}">—:—</div>
                            </div>
                        `).join('')}
                    </div>` : ''}` + html;
                } catch(e) { console.error('Coin summary error', e); }
            } else {
                title.textContent = 'Incentives Ledger';
            }
            
            let data = [];
            if (type === 'dividends') {
                const res = await apiCall('/api/admin/incentives', 'POST', { tx_type: 'ALL' });
                data = res;
            } else {
                data = await api.getAdminTransactions('COIN_AIRDROP');
            }
            
            html += '<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">Recipient</th><th style="padding:8px;">Type</th><th style="padding:8px;">Description</th><th style="padding:8px;">Amount</th><th style="padding:8px;">Date</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(tx => {
                    const isCoin = tx.currency === 'COIN' || tx.tx_type === 'COIN_AIRDROP';
                    const amtStr = isCoin ? fmt(tx.amount, 2) + ' Coins' : '$' + fmt(tx.amount);
                    html += `<tr style="border-bottom: 1px solid var(--border-light);">
                        <td style="padding:8px;">${tx.member_email || tx.user_email || 'Unknown'}</td>
                        <td style="padding:8px; font-size:0.7rem;">${txLabel(tx.tx_type)}</td>
                        <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary); max-width:300px; overflow:hidden; text-overflow:ellipsis;">${tx.description || ''}</td>
                        <td style="padding:8px; color:${isCoin ? 'var(--accent-gold)' : 'var(--accent-green)'}; font-weight:600;">${amtStr}</td>
                        <td style="padding:8px; font-size:0.65rem; color:var(--text-secondary);">${tx.created_at ? new Date(tx.created_at).toLocaleString() : ''}</td>
                    </tr>`;
                });
            }
        } else if (type === 'email_requests') {
            title.textContent = isKo ? '@teloxlife.com 이메일 관리' : '@teloxlife.com Email Management';
            const [requests, accounts] = await Promise.all([
                api.adminListEmailRequests().catch(() => []),
                api.adminListEmailAccounts().catch(() => [])
            ]);

            const pendingReqs = requests.filter(r => r.status === 'PENDING');
            const activeAccs = accounts.filter(a => a.status === 'ACTIVE');
            const suspendedAccs = accounts.filter(a => a.status === 'SUSPENDED');

            let statsHtml = `
                <div class="balance-grid" style="margin-bottom:20px; display:grid; grid-template-columns: repeat(3, 1fr); gap:15px;">
                    <div class="balance-card" style="padding:15px; text-align:center;">
                        <div class="balance-label">${isKo ? '대기 중인 요청' : 'Pending Requests'}</div>
                        <div class="balance-value" style="font-size:1.5rem; color:${pendingReqs.length > 0 ? 'var(--accent-red)' : 'var(--text-primary)'}">${pendingReqs.length}</div>
                    </div>
                    <div class="balance-card" style="padding:15px; text-align:center;">
                        <div class="balance-label">${isKo ? '활성 계정' : 'Active Accounts'}</div>
                        <div class="balance-value" style="font-size:1.5rem; color:var(--accent-green);">${activeAccs.length}</div>
                    </div>
                    <div class="balance-card" style="padding:15px; text-align:center;">
                        <div class="balance-label">${isKo ? '중지된 계정' : 'Suspended Accounts'}</div>
                        <div class="balance-value" style="font-size:1.5rem; color:var(--text-secondary);">${suspendedAccs.length}</div>
                    </div>
                </div>
            `;

            let pendingTableHtml = `
                <div class="card" style="margin-bottom:20px;">
                    <div class="section-title" style="margin-bottom:12px; font-size:1rem; color:var(--accent-gold);">${isKo ? '이메일 발급 요청 목록' : 'Pending Email Requests'}</div>
                    <div style="overflow-x:auto;">
                        <table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">
                            <tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);">
                                <th style="padding:8px;">${isKo ? '회원 정보' : 'Member'}</th>
                                <th style="padding:8px;">${isKo ? '희망 이메일' : 'Requested Email'}</th>
                                <th style="padding:8px;">${isKo ? '사유' : 'Reason'}</th>
                                <th style="padding:8px;">${isKo ? '요청일' : 'Date'}</th>
                                <th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Actions'}</th>
                            </tr>
            `;

            if (pendingReqs.length === 0) {
                pendingTableHtml += `
                    <tr>
                        <td colspan="5" style="padding:20px; text-align:center; color:var(--text-secondary);">
                            ${isKo ? '대기 중인 요청이 없습니다.' : 'No pending email requests.'}
                        </td>
                    </tr>
                `;
            } else {
                pendingReqs.forEach(r => {
                    const pName = (r.member_name && r.member_name.trim()) || (isKo ? '이름 없음' : 'NoName');
                    const pUname = r.member_telox_id || (r.member_email || 'N/A');
                    pendingTableHtml += `
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:8px;">
                                <div style="font-weight:600;">${pName}</div>
                                <div style="font-size:0.7rem; color:var(--text-secondary)">ID: ${pUname}</div>
                            </td>
                            <td style="padding:8px; font-weight:600; color:var(--accent-gold);">${r.requested_address}@teloxlife.com</td>
                            <td style="padding:8px; max-width:250px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${r.reason || ''}">${r.reason || '-'}</td>
                            <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary);">${new Date(r.created_at).toLocaleString()}</td>
                            <td style="padding:8px; text-align:right; white-space:nowrap;">
                                <button class="btn-primary" style="padding:4px 8px; font-size:0.7rem; background:var(--accent-green); margin-right:4px;" onclick="reviewEmailRequest('${r.id}', 'APPROVED')">${isKo ? '승인' : 'Approve'}</button>
                                <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; border-color:var(--accent-red); color:var(--accent-red);" onclick="reviewEmailRequest('${r.id}', 'REJECTED')">${isKo ? '거절' : 'Reject'}</button>
                            </td>
                        </tr>
                    `;
                });
            }
            pendingTableHtml += `</table></div></div>`;

            let accountsTableHtml = `
                <div class="card">
                    <div class="section-title" style="margin-bottom:12px; font-size:1rem; color:var(--accent-gold);">${isKo ? '발급된 이메일 계정 목록' : 'Issued Email Accounts'}</div>
                    <div style="overflow-x:auto;">
                        <table style="width:100%; border-collapse: collapse; font-size:0.8rem; text-align:left;">
                            <tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);">
                                <th style="padding:8px;">${isKo ? '회원 정보' : 'Member'}</th>
                                <th style="padding:8px;">${isKo ? '이메일 주소' : 'Email Address'}</th>
                                <th style="padding:8px;">${isKo ? '용량 설정' : 'Quota (MB)'}</th>
                                <th style="padding:8px;">${isKo ? '상태' : 'Status'}</th>
                                <th style="padding:8px;">${isKo ? '발급일' : 'Created At'}</th>
                                <th style="padding:8px; text-align:right;">${isKo ? '작업' : 'Actions'}</th>
                            </tr>
            `;

            if (accounts.length === 0) {
                accountsTableHtml += `
                    <tr>
                        <td colspan="6" style="padding:20px; text-align:center; color:var(--text-secondary);">
                            ${isKo ? '발급된 계정이 없습니다.' : 'No issued email accounts.'}
                        </td>
                    </tr>
                `;
            } else {
                accounts.forEach(a => {
                    const aName = (a.member_name && a.member_name.trim()) || (isKo ? '이름 없음' : 'NoName');
                    const aUname = a.member_telox_id || (a.member_email || 'N/A');
                    const statusColor = a.status === 'ACTIVE' ? 'var(--accent-green)' : (a.status === 'SUSPENDED' ? 'var(--accent-gold)' : 'var(--accent-red)');
                    accountsTableHtml += `
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:8px;">
                                <div style="font-weight:600;">${aName}</div>
                                <div style="font-size:0.7rem; color:var(--text-secondary)">ID: ${aUname}</div>
                            </td>
                            <td style="padding:8px; font-weight:600; color:var(--accent-gold);">${a.email_address}</td>
                            <td style="padding:8px;">${a.quota_mb} MB</td>
                            <td style="padding:8px;"><span style="color:${statusColor}; font-size:0.7rem; border:1px solid ${statusColor}; padding:2px 4px; border-radius:4px;">${a.status}</span></td>
                            <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary);">${new Date(a.created_at).toLocaleString()}</td>
                            <td style="padding:8px; text-align:right; white-space:nowrap;">
                                <button class="btn-secondary" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border-color:var(--accent-gold); color:var(--accent-gold);" onclick="changeEmailQuota('${a.id}', ${a.quota_mb})">${isKo ? '용량 변경' : 'Quota'}</button>
                                ${a.status === 'ACTIVE' ? `
                                    <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; border-color:var(--accent-gold); color:var(--accent-gold);" onclick="changeEmailAccountStatus('${a.id}', 'SUSPENDED')">${isKo ? '일시 중지' : 'Suspend'}</button>
                                ` : `
                                    <button class="btn-primary" style="padding:4px 8px; font-size:0.7rem; margin-right:4px; background:var(--accent-green);" onclick="changeEmailAccountStatus('${a.id}', 'ACTIVE')">${isKo ? '활성화' : 'Activate'}</button>
                                `}
                                <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem; border-color:var(--accent-red); color:var(--accent-red);" onclick="changeEmailAccountStatus('${a.id}', 'REVOKED')">${isKo ? '영구 회수' : 'Revoke'}</button>
                            </td>
                        </tr>
                    `;
                });
            }
            accountsTableHtml += `</table></div></div>`;

            content.innerHTML = statsHtml + pendingTableHtml + accountsTableHtml;
            return;
        } else if (type === 'audit') {
            title.textContent = 'Admin Audit Logs';
            const data = await api.getAuditLogs();
            html += '<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">Admin</th><th style="padding:8px;">Action</th><th style="padding:8px;">Details</th><th style="padding:8px;">Date</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(l => {
                    html += `<tr style="border-bottom: 1px solid var(--border-light);">
                        <td style="padding:8px; font-size:0.7rem;">${l.admin_email}</td>
                        <td style="padding:8px; font-size:0.7rem; font-weight:600; color:var(--accent-gold);">${l.action}</td>
                        <td style="padding:8px; font-size:0.65rem; color:var(--text-secondary); max-width:350px; overflow:hidden; text-overflow:ellipsis;">${l.target_type}: ${l.new_value}</td>
                        <td style="padding:8px; font-size:0.7rem;">${new Date(l.created_at).toLocaleString()}</td>
                    </tr>`;
                });
            }
        }
        html += '</table></div>';
        content.innerHTML = html;
        if (type === 'usdt_transactions' && window.renderUsdtTxRows) renderUsdtTxRows(window._usdtTxFilter || 'all');
    } catch (e) {
        content.innerHTML = 'Error loading data: ' + e.message;
    }
};

window.editAdminTx = function (txStr, originalType) { 
    const tx = JSON.parse(decodeURIComponent(txStr)); 
    const m = document.getElementById('modal-container'); 
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-height: 85vh; overflow-y: auto; padding-bottom: 20px;"> <h2>Edit Transaction</h2> <p style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:15px;">Target: ${tx.user_email}</p> <form id="edit-tx-form"> <label style="font-size:0.8rem; color:var(--text-secondary)">Amount</label> <input type="number" id="edit-tx-amount" value="${tx.amount}" step="0.01" required style="margin-bottom:15px;"> <label style="font-size:0.8rem; color:var(--text-secondary)">Description / Reason for Change</label> <input type="text" id="edit-tx-desc" value="${tx.description || ''}" required style="margin-bottom:20px;"> <button type="submit" class="btn-primary" style="width:100%;">${t('update')}</button> </form> <button class="modal-close" onclick="closeModal()">&times;</button> </div></div>`; 
    m.classList.remove('hidden'); 
    document.getElementById('edit-tx-form').onsubmit = async (e) => { 
        e.preventDefault(); 
        const btn = e.target.querySelector("button[type='submit']"); 
        withLock(btn, async () => { 
            const data = { amount: parseFloat(document.getElementById('edit-tx-amount').value), description: document.getElementById('edit-tx-desc').value }; 
            try { 
                await api.updateAdminTransaction(tx.id, data); 
                showToast('Correction Saved & Logged'); 
                closeModal(); 
                showAdminList(originalType); 
            } catch (err) { showToast(err.message); } 
        }); 
    };
};

window.showAdminOrderDetail = async function (orderId) {
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-height:90vh; width:95%; max-width:900px; padding:0; overflow:hidden; border-radius:20px; border:1px solid rgba(255,255,255,0.1); background:var(--bg-primary);">
        <div style="padding:20px 25px; border-bottom:1px solid var(--border-light); background:var(--bg-secondary); display:flex; justify-content:space-between; align-items:center;">
            <div style="display:flex; align-items:center; gap:12px;">
                <div style="width:40px; height:40px; background:var(--accent-gold); border-radius:10px; display:flex; align-items:center; justify-content:center; color:black; font-size:1.2rem;">📦</div>
                <div>
                    <h2 style="margin:0; font-size:1.2rem;">Order Details</h2>
                    <div style="font-size:0.7rem; color:var(--text-secondary); margin-top:2px;">ID: ${orderId}</div>
                </div>
            </div>
            <button class="icon-btn" onclick="closeModal()">&times;</button>
        </div>
        <div id="order-detail-content" style="padding:25px; overflow-y:auto; max-height:calc(90vh - 80px);">
            <div style="text-align:center; padding:40px;">
                <div class="loader" style="margin:0 auto 15px;"></div>
                <div style="color:var(--text-secondary)">Loading comprehensive order data...</div>
            </div>
        </div>
    </div></div>`;
    m.classList.remove('hidden');

    try {
        const o = await api.getAdminOrderDetail(orderId);

        let itemsHtml = '';
        if (o.items && o.items.length) {
            o.items.forEach(it => {
                itemsHtml += `<div style="display:flex; justify-content:space-between; padding:12px; background:rgba(255,255,255,0.02); border-radius:10px; margin-bottom:8px; border:1px solid rgba(255,255,255,0.05);">
                    <div>
                        <div style="font-weight:600; color:var(--accent-gold);">${it.product_name}</div>
                        <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:4px;">Quantity: ${it.quantity} &times; $${fmt(it.unit_price)}</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-weight:700; font-size:1rem;">$${fmt(it.subtotal)}</div>
                    </div>
                </div>`;
            });
        } else {
            itemsHtml = '<div style="text-align:center; padding:20px; background:rgba(255,255,255,0.02); border-radius:10px; color:var(--text-secondary); font-style:italic;">No items found in this order.</div>';
        }

        let txHtml = '';
        if (o.transactions && o.transactions.length) {
            o.transactions.forEach(tx => {
                const isPos = ['COMMISSION', 'DAILY_DIVIDEND', 'POINTS_EARNED', 'DIVIDEND', 'COIN_AIRDROP', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS', 'WALLET_REFUND'].includes(tx.type);
                const isCoin = tx.currency === 'COIN' || tx.type === 'COIN_AIRDROP';
                const icon = getTxTypeIcon(tx.type);
                const typeColor = tx.type === 'COMMISSION' ? 'var(--accent-green)' : (tx.type === 'DAILY_DIVIDEND' ? 'var(--accent-gold)' : (isCoin ? 'var(--accent-gold)' : 'var(--text-primary)'));
                const amtStr = isCoin ? fmt(Math.abs(tx.amount), 2) + ' Coins' : '$' + fmt(Math.abs(tx.amount));
                const amtColor = isCoin ? 'var(--accent-gold)' : (isPos ? 'var(--accent-green)' : 'var(--accent-red)');

                txHtml += `<div style="padding:15px; background:rgba(255,255,255,0.03); border-radius:12px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.05);">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <div style="display:flex; gap:12px; align-items:center;">
                            <div style="width:36px; height:36px; background:rgba(255,255,255,0.05); border-radius:8px; display:flex; align-items:center; justify-content:center; font-size:1.1rem;">${icon}</div>
                            <div>
                                <div style="font-size:0.85rem; font-weight:600;">${tx.recipient_name || tx.recipient}</div>
                                <div style="font-size:0.65rem; color:var(--text-secondary);">${tx.recipient}</div>
                                <div style="font-size:0.7rem; color:${typeColor}; font-weight:700; letter-spacing:0.5px; margin-top:2px;">${tx.type}</div>
                            </div>
                        </div>
                        <div style="text-align:right;">
                            <div style="font-weight:800; font-size:1rem; color:${amtColor}">${isPos ? '+' : '-'}${amtStr}</div>
                            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:4px;">${new Date(tx.created_at).toLocaleTimeString()}</div>
                        </div>
                    </div>
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:10px; border-top:1px solid rgba(255,255,255,0.05); padding-top:8px; line-height:1.4;">${tx.description}</div>
                </div>`;
            });
        } else {
            txHtml = '<div style="text-align:center; padding:30px; background:rgba(255,255,255,0.02); border-radius:10px; color:var(--text-secondary); font-size:0.8rem; border:1px dashed rgba(255,255,255,0.1);">No dividends or point distributions have been processed for this order yet.</div>';
        }

        const statuses = ['PENDING', 'COMPLETED', 'CANCELLED', 'DELIVERED'];
        let statusOpts = '';
        statuses.forEach(s => statusOpts += `<option value="${s}" ${o.status === s ? 'selected' : ''}>${s}</option>`);

        document.getElementById('order-detail-content').innerHTML = `
            <div style="display:grid; grid-template-columns: 320px 1fr; gap:25px;">
                <div style="display:flex; flex-direction:column; gap:20px;">
                    <div class="card" style="margin:0; background:var(--bg-tertiary); border:1px solid rgba(255,215,0,0.1);">
                        <div style="margin-bottom:15px;">
                            <label style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; font-weight:700; letter-spacing:1px;">Customer Info</label>
                            <div style="font-weight:700; font-size:0.95rem; margin-top:5px; word-break:break-all;">${o.user_email}</div>
                        </div>
                        
                        <div style="margin-bottom:15px;">
                            <label style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; font-weight:700; letter-spacing:1px;">Purchase Date</label>
                            <div style="font-size:0.85rem; margin-top:5px;">${new Date(o.created_at).toLocaleString()}</div>
                        </div>
                        
                        <div style="margin-bottom:5px;">
                            <label style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; font-weight:700; letter-spacing:1px;">Modify Status</label>
                            <div style="display:flex; gap:8px; margin-top:8px;">
                                <select id="detail-status-select" style="flex:1; padding:10px; background:var(--bg-primary); color:white; border:1px solid var(--border-light); border-radius:8px; font-size:0.85rem;">
                                    ${statusOpts}
                                </select>
                                <button class="btn-primary" style="padding:10px 15px;" onclick="updateOrderStatus('${o.id}', document.getElementById('detail-status-select').value)">Save</button>
                            </div>
                        </div>
                    </div>
                    
                    <div class="card" style="margin:0; background:linear-gradient(135deg, rgba(255,215,0,0.05) 0%, rgba(0,0,0,0) 100%);">
                        <div class="section-title" style="font-size:0.8rem; margin-bottom:15px; color:var(--text-secondary);">Order Financials</div>
                        <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                            <span style="font-size:0.85rem;">Order Subtotal</span>
                            <span style="font-weight:700; font-size:1rem; color:var(--text-primary);">$${fmt(o.total_amount)}</span>
                        </div>
                        ${(o.pay_cash_wallet || 0) > 0 ? `
                        <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:0.8rem; color:var(--text-secondary);">
                            <span>💵 Cash Portion</span>
                            <span>$${fmt(o.pay_cash_wallet)} <small>(+$${fmt(o.fee_cash_wallet)} fee)</small></span>
                        </div>` : ''}
                        ${(o.pay_usdt_wallet || 0) > 0 ? `
                        <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:0.8rem; color:var(--text-secondary);">
                            <span>💎 USDT Portion</span>
                            <span>$${fmt(o.pay_usdt_wallet)} <small>(+$${fmt(o.fee_usdt_wallet)} fee)</small></span>
                        </div>` : ''}
                        ${(o.pay_new_money || 0) > 0 ? `
                        <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:0.8rem; color:var(--text-secondary);">
                            <span>🏦 New Money Portion</span>
                            <span>$${fmt(o.pay_new_money)} <small>(+$${fmt(o.fee_new_money)} fee)</small></span>
                        </div>` : ''}
                        
                        <div style="display:flex; justify-content:space-between; margin-bottom:10px; border-top:1px dashed rgba(255,255,255,0.05); padding-top:10px; margin-top:5px;">
                            <span style="font-size:0.85rem; font-weight:700;">Gross Total</span>
                            <span style="font-weight:800; font-size:1.2rem; color:var(--accent-gold);">$${fmt(parseFloat(o.total_amount) + parseFloat(o.fee_cash_wallet || 0) + parseFloat(o.fee_usdt_wallet || 0) + parseFloat(o.fee_new_money || 0))}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; border-top:1px solid rgba(255,255,255,0.05); padding-top:10px;">
                            <span style="font-size:0.85rem;">Incentive Points</span>
                            <span style="color:var(--accent-green); font-weight:700;">+${fmt(o.points_earned, 0)} Pts</span>
                        </div>
                    </div>
                </div>
                
                <div style="display:flex; flex-direction:column; gap:25px;">
                    <div>
                        <h3 style="font-size:0.9rem; margin:0 0 15px 5px; color:var(--text-secondary); text-transform:uppercase; letter-spacing:1px;">🛒 Purchased Items</h3>
                        ${itemsHtml}
                    </div>
                    
                    <div>
                        <h3 style="font-size:0.9rem; margin:0 0 15px 5px; color:var(--text-secondary); text-transform:uppercase; letter-spacing:1px;">🧬 Network Distribution History</h3>
                        <div style="max-height:450px; overflow-y:auto; padding-right:8px; display:flex; flex-direction:column;">
                            ${txHtml}
                        </div>
                    </div>
                </div>
            </div>
        `;
    } catch (err) {
        document.getElementById('order-detail-content').innerHTML = `
            <div style="text-align:center; padding:40px; color:var(--accent-red);">
                <div style="font-size:3rem; margin-bottom:15px;">⚠️</div>
                <div style="font-weight:700; margin-bottom:10px;">Failed to load order details</div>
                <div style="font-size:0.85rem; opacity:0.8;">${err.message}</div>
                <button class="btn-outline" style="margin-top:20px;" onclick="showAdminOrderDetail('${orderId}')">Try Again</button>
            </div>`;
    }
};

function getTxTypeIcon(type) {
    switch (type) {
        case 'PURCHASE': return '🛒';
        case 'PURCHASE_REVERSAL': return '↩️';
        case 'POINTS_EARNED': return '⭐';
        case 'COMMISSION': return '💰';
        case 'COMMISSION_REVERSAL': return '↩️';
        case 'DAILY_DIVIDEND': return '💎';
        case 'DAILY_DIVIDEND_REVERSAL': return '↩️';
        case 'DIVIDEND': return '💎';
        case 'COIN_AIRDROP': return '🪙';
        case 'COIN_AIRDROP_REVERSAL': return '↩️';
        case 'RANK_BONUS': return '🎖️';
        case 'RANK_BONUS_REVERSAL': return '↩️';
        case 'CENTER_BONUS': return '🏢';
        case 'CENTER_BONUS_REVERSAL': return '↩️';
        case 'BRANCH_BONUS': return '🏬';
        case 'BRANCH_BONUS_REVERSAL': return '↩️';
        case 'ORDER_CANCELLED': return '🚫';
        case 'WALLET_REFUND': return '🔄';
        case 'WALLET_PURCHASE': return '💳';
        case 'AGENT_FEE': return '📋';
        case 'CASHOUT_COMMISSION': return '📋';
        case 'PAYOUT': return '💸';
        default: return '📄';
    }
}

window.renderAdminProductsList = async function () {
    const list = document.getElementById('admin-products-list');
    if (!list) return;
    list.innerHTML = 'Loading products...';
    try {
        const products = await api.getProducts();
        window.adminProductsMap = {};
        let html = '<div style="overflow-x:auto;"><table style="width:100%; border-collapse:collapse; font-size:0.75rem;">';
        html += '<tr style="border-bottom:1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px; text-align:left;">Product</th><th style="padding:8px; text-align:left;">Price</th><th style="padding:8px; text-align:right;">Actions</th></tr>';
        products.forEach(p => {
            window.adminProductsMap[p.id] = p;
            html += `<tr style="border-bottom:1px solid var(--border-light);">
                <td style="padding:8px;">
                    <div style="font-weight:600;">${p.name_en}</div>
                    <div style="font-size:0.6rem; color:var(--text-secondary); max-width:200px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${p.description}</div>
                </td>
                <td style="padding:8px;">$${fmt(p.price)}</td>
                <td style="padding:8px; text-align:right;">
                    <button class="btn-outline" style="padding:4px 8px; font-size:0.7rem;" onclick="editProduct('${p.id}')">Edit</button>
                </td>
            </tr>`;
        });
        html += '</table></div>';
        list.innerHTML = html;
    } catch (e) {
        list.innerHTML = '<div style="color:var(--accent-red); padding:10px;">Error loading products</div>';
        console.error('Error in renderAdminProductsList:', e);
    }
};

window.updateOrderStatus = async function (orderId, status) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    
    let warningHtml = '';
    let btnColor = 'var(--accent-blue)';
    if (status === 'CANCELLED') {
        btnColor = 'var(--accent-red)';
        warningHtml = `
            <div style="margin:15px 0; padding:12px; background:rgba(239,68,68,0.1); border:1px solid var(--accent-red); border-radius:8px; text-align:left; font-size:0.8rem; line-height:1.4; color:#ff9e9e;">
                ⚠️ <strong>${isKo ? '경고:' : 'WARNING:'}</strong> ${isKo ? '주문 상태를 취소(CANCELLED)로 변경하면 모든 MLM 수당(수수료, 직급 보너스, 공유 풀 지급 등)이 완전히 롤백되며 영향을 받는 모든 회원의 지갑 잔액이 반환 및 차감됩니다.' : 'Changing order status to CANCELLED will fully rollback all MLM distributions (commissions, rank bonuses, pool payouts, etc.) and reverse wallet balances for all affected members.'}
            </div>
        `;
    }
    
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:450px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative;">
                <h2 style="color:${status === 'CANCELLED' ? 'var(--accent-red)' : 'var(--accent-gold)'}; margin-bottom:15px; font-size:1.4rem;">📦 ${isKo ? '주문 상태 변경' : 'Update Order Status'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:10px; line-height:1.5;">
                    ${isKo ? `주문 상태를 <strong>${status}</strong>(으)로 변경하시겠습니까?` : `Are you sure you want to change this order status to <strong>${status}</strong>?`}
                </p>
                ${warningHtml}
                <div style="display:flex; gap:12px; justify-content:center; margin-top:20px;">
                    <button id="btn-order-status-confirm" class="btn-primary" style="flex:1; padding:10px; background:${btnColor}; border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;">${isKo ? '확인' : 'Confirm'}</button>
                    <button class="btn-secondary" style="flex:1; padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
    
    document.getElementById('btn-order-status-confirm').onclick = async () => {
        const isCompleting = status === 'COMPLETED';
        closeModal();
        const overlayId = showProcessingOverlay(isKo
            ? (isCompleting ? '수익 분배 처리 중...' : '주문 상태 처리 중...')
            : (isCompleting ? 'Processing Distribution...' : 'Processing order status...'),
            isKo
            ? '모든 관련 회원 지갑에 수당이 분배되고 있습니다. 잠시만 기다려 주세요.'
            : isCompleting
                ? 'Calculating and distributing commissions, rank bonuses and pool payouts to all qualified members. Please wait — this may take a moment as the network grows.'
                : 'Updating the order. Please wait — this may take a moment.');
        try {
            await api.updateOrderStatus(orderId, status);
            hideProcessingOverlay(overlayId);
            if (isCompleting) {
                showSuccessCelebration(isKo
                    ? '분배 완료! 모든 수당이 회원 지갑에 지급되었습니다.'
                    : 'Distribution Complete! All commissions and bonuses have been credited to member wallets.');
            } else {
                showBigSuccess(isKo ? '주문 상태가 업데이트되었습니다.' : 'Order status updated successfully.');
            }
            if (window.refreshAdminDashboard) {
                await window.refreshAdminDashboard();
            }
            if (window.currentAdminListType === 'sales') {
                showAdminList('sales');
            }
        } catch (e) {
            hideProcessingOverlay(overlayId);
            showToast(isKo ? '업데이트 실패: ' + e.message : 'Failed to update status: ' + e.message);
            console.error('Error in updateOrderStatus:', e);
        }
    };
};

let _processingOverlayStyleAdded = false;

window._ensureProcessingStyles = function() {
    if (_processingOverlayStyleAdded || document.getElementById('processing-overlay-style')) {
        _processingOverlayStyleAdded = true;
        return;
    }
    const style = document.createElement('style');
    style.id = 'processing-overlay-style';
    style.textContent = `
        @keyframes spin-slow { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes processing-pulse { 0%, 100% { opacity: 0.4; } 50% { opacity: 1; } }
        @keyframes processing-bar { 0% { left: -35%; } 100% { left: 100%; } }
        @keyframes success-pop { 0% { transform: scale(0.6); opacity: 0; } 60% { transform: scale(1.08); } 100% { transform: scale(1); opacity: 1; } }
        @keyframes success-check { 0% { stroke-dashoffset: 40; } 100% { stroke-dashoffset: 0; } }
        @keyframes success-glow { 0%, 100% { box-shadow: 0 0 30px rgba(34, 197, 94, 0.5); } 50% { box-shadow: 0 0 60px rgba(34, 197, 94, 0.9); } }
        @keyframes confetti-fall { 0% { transform: translateY(-10vh) rotate(0deg); opacity: 1; } 100% { transform: translateY(110vh) rotate(720deg); opacity: 0; } }
        #processing-overlay { position: fixed; inset: 0; z-index: 99999; display: flex; align-items: center; justify-content: center; background: rgba(5, 8, 14, 0.88); backdrop-filter: blur(6px); font-family: inherit; }
        #processing-overlay .proc-card { background: var(--bg-secondary); border: 1px solid var(--accent-gold); border-radius: 16px; padding: 40px 48px; max-width: 460px; width: 90%; text-align: center; position: relative; overflow: hidden; box-shadow: 0 0 50px rgba(212, 175, 55, 0.25); }
        #processing-overlay .proc-spinner { width: 72px; height: 72px; margin: 0 auto 20px; border: 5px solid rgba(212, 175, 55, 0.2); border-top-color: var(--accent-gold); border-radius: 50%; animation: spin-slow 0.9s linear infinite; }
        #processing-overlay .proc-title { font-size: 1.35rem; font-weight: 800; color: var(--accent-gold); margin-bottom: 12px; animation: processing-pulse 1.5s ease-in-out infinite; }
        #processing-overlay .proc-sub { font-size: 0.9rem; color: var(--text-secondary); line-height: 1.6; margin-bottom: 24px; }
        #processing-overlay .proc-bar-wrap { height: 6px; background: rgba(255, 255, 255, 0.08); border-radius: 3px; overflow: hidden; position: relative; }
        #processing-overlay .proc-bar { position: absolute; top: 0; bottom: 0; width: 35%; background: linear-gradient(90deg, transparent, var(--accent-gold), transparent); border-radius: 3px; animation: processing-bar 1.3s linear infinite; }
        #processing-overlay .proc-meta { margin-top: 14px; font-size: 0.75rem; color: var(--text-muted); }
        #processing-overlay .proc-dots::after { content: '...'; animation: processing-pulse 1s ease-in-out infinite; }
    `;
    document.head.appendChild(style);
    _processingOverlayStyleAdded = true;
};

window.showProcessingOverlay = function(title, subtitle) {
    _ensureProcessingStyles();
    const overlay = document.createElement('div');
    overlay.id = 'processing-overlay';
    overlay.innerHTML = `
        <div class="proc-card">
            <div class="proc-spinner"></div>
            <div class="proc-title">${title}</div>
            <div class="proc-sub">${subtitle}</div>
            <div class="proc-bar-wrap"><div class="proc-bar"></div></div>
            <div class="proc-meta">${title}<span class="proc-dots"></span></div>
        </div>
    `;
    document.body.appendChild(overlay);
    return overlay;
};

window.hideProcessingOverlay = function(overlay) {
    if (overlay && overlay.parentElement) {
        overlay.style.transition = 'opacity 0.3s ease';
        overlay.style.opacity = '0';
        setTimeout(() => overlay.remove(), 300);
    }
};

window.showSuccessCelebration = function(message) {
    _ensureProcessingStyles();
    const colors = ['#d4af37', '#22c55e', '#f59e0b', '#ef4444', '#0ea5e9', '#a855f7', '#f97316'];
    let confetti = '';
    for (let i = 0; i < 60; i++) {
        const left = Math.random() * 100;
        const delay = Math.random() * 1.5;
        const duration = 2.5 + Math.random() * 2;
        const size = 6 + Math.random() * 8;
        const color = colors[Math.floor(Math.random() * colors.length)];
        confetti += `<div style="position:absolute; top:0; left:${left}%; width:${size}px; height:${size * 0.5}px; background:${color}; border-radius:2px; animation:confetti-fall ${duration}s linear ${delay}s infinite;"></div>`;
    }
    const el = document.createElement('div');
    el.id = 'processing-overlay';
    el.style.cssText = 'position:fixed; inset:0; z-index:99999; display:flex; align-items:center; justify-content:center; background:rgba(5,8,14,0.9); backdrop-filter:blur(6px);';
    el.innerHTML = `
        <div style="position:absolute; inset:0; overflow:hidden; pointer-events:none;">${confetti}</div>
        <div style="background:linear-gradient(135deg, #0f1a12 0%, #1a2a1c 100%); border:2px solid var(--accent-green); border-radius:20px; padding:48px 56px; max-width:520px; width:90%; text-align:center; animation:success-pop 0.5s ease, success-glow 2s ease-in-out infinite; position:relative;">
            <svg width="90" height="90" viewBox="0 0 52 52" style="margin:0 auto 16px; display:block;">
                <circle cx="26" cy="26" r="24" fill="none" stroke="var(--accent-green)" stroke-width="3"/>
                <path d="M14 27l8 8 16-16" fill="none" stroke="var(--accent-green)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:40; stroke-dashoffset:40; animation:success-check 0.6s ease 0.3s forwards;"/>
            </svg>
            <div style="font-size:1.5rem; font-weight:800; color:var(--accent-green); margin-bottom:10px;">✅ DISTRIBUTION COMPLETE</div>
            <div style="font-size:0.95rem; color:var(--text-primary); line-height:1.6; margin-bottom:22px;">${message}</div>
            <button onclick="this.closest('#processing-overlay').remove()" class="btn-primary" style="padding:12px 40px; background:var(--accent-green); border:none; color:#04150a; font-weight:800; border-radius:8px; cursor:pointer; font-size:0.95rem;">OK</button>
        </div>
    `;
    document.body.appendChild(el);
    const okBtn = el.querySelector('button');
    if (okBtn) okBtn.focus();
};

window.showBigSuccess = function(message) {
    _ensureProcessingStyles();
    const el = document.createElement('div');
    el.id = 'processing-overlay';
    el.style.cssText = 'position:fixed; inset:0; z-index:99999; display:flex; align-items:center; justify-content:center; background:rgba(5,8,14,0.9); backdrop-filter:blur(6px);';
    el.innerHTML = `
        <div style="background:var(--bg-secondary); border:2px solid var(--accent-green); border-radius:20px; padding:48px 56px; max-width:520px; width:90%; text-align:center; animation:success-pop 0.5s ease, success-glow 2s ease-in-out infinite;">
            <div style="font-size:3rem; margin-bottom:12px;">✅</div>
            <div style="font-size:1.4rem; font-weight:800; color:var(--accent-green); margin-bottom:10px;">SUCCESS</div>
            <div style="font-size:0.95rem; color:var(--text-primary); line-height:1.6; margin-bottom:22px;">${message}</div>
            <button onclick="this.closest('#processing-overlay').remove()" class="btn-primary" style="padding:12px 40px; background:var(--accent-green); border:none; color:#04150a; font-weight:800; border-radius:8px; cursor:pointer; font-size:0.95rem;">OK</button>
        </div>
    `;
    document.body.appendChild(el);
    const okBtn = el.querySelector('button');
    if (okBtn) okBtn.focus();
};

window.showAdminNetworkTree = async function () {
    const m = document.getElementById("modal-container");
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="width:100vw; height:100vh; max-width:100vw; max-height:100vh; padding:0; border-radius:0; position:relative;">
        <div style="position:absolute; top:15px; left:15px; z-index:1000; display:flex; gap:10px;">
            <button class="btn-outline" style="background:rgba(0,0,0,0.7); padding:5px 15px;" onclick="NetworkVisualizer.zoomIn()">+</button>
            <button class="btn-outline" style="background:rgba(0,0,0,0.7); padding:5px 15px;" onclick="NetworkVisualizer.zoomOut()">-</button>
            <button class="btn-outline" style="background:rgba(0,0,0,0.7); padding:5px 15px;" onclick="NetworkVisualizer.resetView()">Reset</button>
        </div>
        <button class="modal-close" style="z-index:1000; background:var(--bg-secondary); border-radius:50%; width:36px; height:36px; display:flex; justify-content:center; align-items:center; border:1px solid var(--border-light); position:absolute; top:15px; right:15px; color:white; cursor:pointer;" onclick="closeModal()">&times;</button>
        <div id="admin-tree-container" style="width:100%; height:100%; background:#0b0e14;"><canvas id="admin-tree-canvas"></canvas></div>
        <div id="admin-node-tooltip" class="hidden" style="position:fixed; background:rgba(0,0,0,0.9); border:1px solid #444; padding:10px; border-radius:8px; pointer-events:none; z-index:1000; font-size:0.8rem; min-width:150px;"></div>
    </div></div>`;
    m.classList.remove("hidden");
    const canvas = document.getElementById("admin-tree-canvas");
    const container = document.getElementById('admin-tree-container');
    canvas.width = container.clientWidth;
    canvas.height = container.clientHeight;
    try {
        const tree = await api.getAdminNetworkTree();
        NetworkVisualizer.init(canvas, tree, true);
    } catch (err) {
        showToast(err.message);
    }
};

window.editAdminUser = function (userId) {
    const u = (window.adminUsersMap && window.adminUsersMap[userId]) || {};
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-height: 85vh; overflow-y: auto; padding-bottom: 20px;">
        <h2>${isKo ? '회원 정보 수정' : 'Edit Member'}</h2>
        <form id="edit-user-form">
            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '이름' : 'Name'}</label>
            <input type="text" id="edit-user-name" value="${u.full_name || ''}" required style="margin-bottom:15px; width:100%;">

            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '이메일 주소' : 'Email Address'}</label>
            <input type="email" id="edit-user-email" value="${u.email || ''}" required style="margin-bottom:15px; width:100%;">

            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '사용자 이름 (Username)' : 'Username'}</label>
            <input type="text" id="edit-user-username" value="${u.username || ''}" required style="margin-bottom:15px; width:100%;" placeholder="${isKo ? '영문, 숫자, _ 기호만 허용 (최소 4자)' : 'Alphanumeric & underscores, min 4 chars'}">

            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '새 비밀번호 (변경할 경우만 입력)' : 'New Password (only to change)'}</label>
            <div style="position:relative;">
                <input type="password" id="edit-user-password" placeholder="${isKo ? '변경할 비밀번호 입력...' : 'Enter new password to change...'}" style="margin-bottom:15px; width:100%; padding-right:42px;">
                <button type="button" id="edit-user-password-peek" onclick="togglePasswordPeek('edit-user-password','edit-user-password-peek')" style="position:absolute; right:8px; top:4px; background:transparent; border:none; cursor:pointer; font-size:1rem; padding:6px; opacity:0.55; color:var(--text-secondary);" title="Show">👁</button>
            </div>

            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '직급' : 'Rank'}</label>
            <input type="text" id="edit-user-rank" value="${u.rank || 'General'}" required style="margin-bottom:15px; width:100%;">
            
            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '상태 (활성/삭제)' : 'Status (active/deleted)'}</label>
            <input type="text" id="edit-user-status" value="${u.status}" required style="margin-bottom:15px; width:100%;">

            <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '추천자 (TeloX ID 또는 이메일)' : 'Sponsor (TeloX ID or Email)'}</label>
            <input type="text" id="edit-user-sponsor" value="${u.sponsor_info || ''}" placeholder="${isKo ? '추천자 TeloX ID 또는 이메일 입력...' : 'Enter sponsor TeloX ID or Email...'}" style="margin-bottom:15px; width:100%;">

            <div style="display:grid; grid-template-columns: 3fr 1fr; gap:10px; margin-bottom:15px;">
                <div>
                    <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '상위선 (Upline - TeloX ID, 이메일 또는 유저네임)' : 'Upline (TeloX ID, Email or Username)'}</label>
                    <input type="text" id="edit-user-upline" value="${u.upline_info || ''}" placeholder="${isKo ? '상위선 TeloX ID, 이메일 또는 유저네임...' : 'Enter upline TeloX ID, Email or Username...'}" style="width:100%; margin-bottom:0;">
                </div>
                <div>
                    <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '위치' : 'Position'}</label>
                    <select id="edit-user-position" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.85rem; margin-bottom:0;">
                        <option value="" ${!u.position ? 'selected' : ''}>${isKo ? '선택안함' : 'None'}</option>
                        <option value="LEFT" ${u.position === 'LEFT' ? 'selected' : ''}>${isKo ? '좌측 (LEFT)' : 'LEFT'}</option>
                        <option value="RIGHT" ${u.position === 'RIGHT' ? 'selected' : ''}>${isKo ? '우측 (RIGHT)' : 'RIGHT'}</option>
                    </select>
                </div>
            </div>

            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin-bottom:15px;">
                <div>
                    <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '센터 이름' : 'Center Name'}</label>
                    <input type="text" id="edit-user-center-val" value="${u.center || ''}" style="width:100%; margin-bottom:0;" placeholder="e.g. BaldEagle, Kingdom">
                </div>
                <div>
                    <label style="font-size:0.8rem; color:var(--text-secondary)">${isKo ? '지사 이름' : 'Branch Name'}</label>
                    <input type="text" id="edit-user-branch-val" value="${u.branch || ''}" style="width:100%; margin-bottom:0;" placeholder="e.g. USA Branch">
                </div>
            </div>

            <div style="display:flex; gap:20px; margin-bottom:20px;">
                <label style="display:flex; align-items:center; gap:8px; cursor:pointer;">
                    <input type="checkbox" id="edit-user-center" ${u.is_center_role ? 'checked' : ''}> ${isKo ? '센터장 권한' : 'Center Head Role'}
                </label>
                <label style="display:flex; align-items:center; gap:8px; cursor:pointer;">
                    <input type="checkbox" id="edit-user-branch" ${u.is_branch_role ? 'checked' : ''}> ${isKo ? '지사장 권한' : 'Branch Head Role'}
                </label>
            </div>

            <button type="submit" class="btn-primary" style="width:100%;">${isKo ? '회원 정보 업데이트' : 'Update Member'}</button>
        </form> <button class="modal-close" onclick="closeModal()">&times;</button> </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('edit-user-form').onsubmit = async (e) => {
        e.preventDefault();
        const data = {
            full_name: document.getElementById('edit-user-name').value,
            email: document.getElementById('edit-user-email').value,
            username: document.getElementById('edit-user-username').value.trim(),
            rank: document.getElementById('edit-user-rank').value,
            status: document.getElementById('edit-user-status').value,
            sponsor_id: document.getElementById('edit-user-sponsor').value.trim(),
            upline_id: document.getElementById('edit-user-upline').value.trim(),
            position: document.getElementById('edit-user-position').value,
            is_center_role: document.getElementById('edit-user-center').checked,
            is_branch_role: document.getElementById('edit-user-branch').checked,
            center: document.getElementById('edit-user-center-val').value,
            branch: document.getElementById('edit-user-branch-val').value
        };
        const pwdVal = document.getElementById('edit-user-password').value;
        if (pwdVal && pwdVal.trim() !== '') {
            data.password = pwdVal.trim();
        }
        try {
            await api.updateAdminUser(u.id, data);
            showToast(isKo ? '회원 정보가 업데이트되었습니다.' : 'Member Updated');
            closeModal();
            showAdminList(window.currentAdminListType || 'users');
        } catch (err) { showToast(err.message); }
    };
};

window.editProduct = function (productId) {
    const p = (window.adminProductsMap && window.adminProductsMap[productId]) || {};
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width:500px; padding:20px;"> 
        <h2>Edit Product</h2> 
        <form id="edit-product-form"> 
            <label>Name (EN)</label> <input type="text" id="edit-p-name-en" value="${p.name_en}" required style="width:100%; margin-bottom:10px;"> 
            <label>Name (KO)</label> <input type="text" id="edit-p-name-ko" value="${p.name_ko || ''}" style="width:100%; margin-bottom:10px;"> 
            <label>Price</label> <input type="number" id="edit-p-price" value="${p.price}" step="0.01" required style="width:100%; margin-bottom:10px;"> 
            <label>Image URL</label> <input type="text" id="edit-p-image" value="${p.image_url || ''}" style="width:100%; margin-bottom:5px;">
            <input type="file" id="edit-p-file" style="margin-bottom:15px; font-size:0.8rem;">
            <button type="submit" class="btn-primary" style="width:100%;">Save Changes</button> 
        </form> <button class="modal-close" onclick="closeModal()">&times;</button> </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('edit-product-form').onsubmit = async (e) => {
        e.preventDefault();
        let imageUrl = document.getElementById('edit-p-image').value;
        const fileInput = document.getElementById('edit-p-file');
        if (fileInput.files.length > 0) {
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            const uploadRes = await fetch('/api/admin/products/upload', {
                method: 'POST',
                headers: { 'Authorization': 'Bearer ' + state.token },
                body: formData
            });
            const uploadData = await uploadRes.json();
            if (uploadData.image_url) imageUrl = uploadData.image_url;
        }
        const data = { 
            name_en: document.getElementById('edit-p-name-en').value, 
            name_ko: document.getElementById('edit-p-name-ko').value, 
            price: parseFloat(document.getElementById('edit-p-price').value), 
            image_url: imageUrl 
        };
        try { 
            await api.updateAdminProduct(p.id, data); 
            showToast('Product Updated'); 
            closeModal(); 
            renderAdminProductsList(); 
        } catch (err) { showToast(err.message); }
    };
};

window.addProduct = function () {
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width:500px; padding:20px;"> 
        <h2>Add Product</h2> 
        <form id="add-product-form"> 
            <label>Name (EN)</label> <input type="text" id="add-p-name-en" required style="width:100%; margin-bottom:10px;"> 
            <label>Name (KO)</label> <input type="text" id="add-p-name-ko" style="width:100%; margin-bottom:10px;"> 
            <label>Description</label> <input type="text" id="add-p-desc" style="width:100%; margin-bottom:10px;"> 
            <label>Price</label> <input type="number" id="add-p-price" step="0.01" required style="width:100%; margin-bottom:10px;"> 
            <label>Product Image</label> <input type="file" id="add-p-file" style="margin-bottom:15px; width:100%; font-size:0.8rem;">
            <button type="submit" class="btn-primary" style="width:100%;">Add Product</button> 
        </form> <button class="modal-close" onclick="closeModal()">&times;</button> </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('add-product-form').onsubmit = async (e) => {
        e.preventDefault();
        let imageUrl = '';
        const fileInput = document.getElementById('add-p-file');
        if (fileInput.files.length > 0) {
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            try {
                const uploadRes = await fetch('/api/admin/products/upload', {
                    method: 'POST',
                    headers: { 'Authorization': 'Bearer ' + state.token },
                    body: formData
                });
                const uploadData = await uploadRes.json();
                if (uploadData.image_url) imageUrl = uploadData.image_url;
            } catch (err) { console.error('Upload failed', err); }
        }
        const data = { 
            name_en: document.getElementById('add-p-name-en').value, 
            name_ko: document.getElementById('add-p-name-ko').value,
            description: document.getElementById('add-p-desc').value,
            price: parseFloat(document.getElementById('add-p-price').value),
            image_url: imageUrl,
            m_volume: 0 
        };
        try { 
            await api.addAdminProduct(data); 
            showToast('Product Added'); 
            closeModal(); 
            renderAdminProductsList(); 
        } catch (err) { showToast(err.message); }
    };
};

window.handlePayoutAction = async function(reqId, status) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    const title = status === 'PAID' ? (isKo ? '지급 승인' : 'Approve Payout') : (isKo ? '지급 거절' : 'Reject Payout');
    const btnLabel = status === 'PAID' ? (isKo ? '승인 완료' : 'Complete Approval') : (isKo ? '거절 처리' : 'Reject Request');
    const placeholder = status === 'PAID' ? (isKo ? '이체 정보 (TxID 등)' : 'Transaction Info (TxID, etc.)') : (isKo ? '거절 사유' : 'Reason for rejection');

    m.innerHTML = `<div class="modal-backdrop">
        <div class="modal-content" style="max-width:400px;">
            <h2>${title}</h2>
            <div style="margin:20px 0;">
                <label style="display:block; font-size:0.8rem; color:var(--text-secondary); margin-bottom:8px;">${isKo ? '관리자 메모' : 'Admin Notes'}</label>
                <textarea id="payout-notes" placeholder="${placeholder}" style="width:100%; height:100px; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-family:inherit;"></textarea>
            </div>
            <div style="display:flex; gap:10px;">
                <button id="payout-action-go" class="btn-primary" style="flex:1; padding:12px;" onclick="this.disabled=true;this.style.opacity='0.6';submitPayoutAction('${reqId}', '${status}')">${btnLabel}</button>
                <button class="btn-outline" style="flex:1; padding:12px;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
            </div>
            <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
    </div>`;
    m.classList.remove('hidden');
};

window.submitPayoutAction = async function(reqId, status) {
    const notes = document.getElementById('payout-notes').value;
    if (status === 'REJECTED' && !notes) return showToast(state.currentLang === 'ko' ? '거절 사유를 입력해주세요.' : 'Please enter a reason for rejection.');
    
    try {
        await api.processPayoutRequest(reqId, status, notes);
        showToast(state.currentLang === 'ko' ? '출금 요청이 처리되었습니다.' : 'Payout processed successfully');
        closeModal();
        if (window.refreshAdminDashboard) {
            await window.refreshAdminDashboard();
        }
        if (window.currentAdminListType === 'payout_requests') {
            showAdminList('payout_requests');
        }
    } catch (e) {
        const msg = String(e.message || '');
        showToast(/already processed/i.test(msg)
            ? (state.currentLang === 'ko' ? '\uc774\ubbf8 \ucc98\ub9ac\ub41c \uc694\uccad\uc785\ub2c8\ub2e4. \ubaa9\ub85d\uc744 \uc0c8\ub85c\uace0\uce68\ud588\uc2b5\ub2c8\ub2e4.' : 'Already processed by another admin. List refreshed.')
            : msg);
        const _go = document.getElementById('payout-action-go');
        if (_go) { _go.disabled = false; _go.style.opacity = '1'; }
        if (window.currentAdminListType === 'payout_requests') {
            showAdminList('payout_requests').catch(function(){});
        }
    }
};

window.openDesignateModal = function() {
    const users = window.lastAdminUsersList || [];
    const isKo = state.currentLang === 'ko';
    
    // Create and append the sub-modal to body
    const sub = document.createElement('div');
    sub.id = 'designate-sub-modal';
    sub.innerHTML = `
    <div class="modal-backdrop" style="z-index: 10000;">
        <div class="modal-content" style="max-width:500px; padding:20px; position:relative; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px;">
            <h2 style="font-size:1.2rem; font-weight:800; margin-bottom:20px; color:white;">
                ${isKo ? '신규 센터/지사 지정' : 'Designate Center or Branch'}
            </h2>
            <form id="desig-form">
                <div style="margin-bottom:15px;">
                    <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                        ${isKo ? '대상 회원 (이메일 또는 TeloX ID 입력)' : 'Target Member (Enter Email or TeloX ID)'}
                    </label>
                    <input type="text" id="desig-search" required style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;" placeholder="e.g. member@example.com">
                </div>
                
                <div style="display:flex; gap:20px; margin-bottom:15px;">
                    <label style="display:flex; align-items:center; gap:8px; cursor:pointer; font-size:0.85rem; color:white;">
                        <input type="checkbox" id="desig-center-check"> ${isKo ? '센터장 지정' : 'Designate Center Head'}
                    </label>
                    <label style="display:flex; align-items:center; gap:8px; cursor:pointer; font-size:0.85rem; color:white;">
                        <input type="checkbox" id="desig-branch-check"> ${isKo ? '지사장 지정' : 'Designate Branch Head'}
                    </label>
                </div>
                
                <div id="desig-center-fields" style="display:none; margin-bottom:15px;">
                    <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                        ${isKo ? '센터 이름' : 'Center Name'}
                    </label>
                    <input type="text" id="desig-center-name" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;" placeholder="e.g. Kingdom, BaldEagle">
                </div>
                
                <div id="desig-branch-fields" style="display:none; margin-bottom:15px;">
                    <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                        ${isKo ? '지사 이름' : 'Branch Name'}
                    </label>
                    <input type="text" id="desig-branch-name" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;" placeholder="e.g. USA Branch">
                </div>
                
                <div style="display:flex; gap:10px; margin-top:20px;">
                    <button type="submit" class="btn-primary" style="flex:2; padding:12px;">${isKo ? '지정 완료' : 'Confirm Designation'}</button>
                    <button type="button" class="btn-outline" style="flex:1; padding:12px;" onclick="closeSubModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
            </form>
            <button class="modal-close" onclick="closeSubModal()">&times;</button>
        </div>
    </div>`;
    
    document.body.appendChild(sub);
    
    // Toggle field visibility on checkbox click
    const cCheck = document.getElementById('desig-center-check');
    const bCheck = document.getElementById('desig-branch-check');
    const cFields = document.getElementById('desig-center-fields');
    const bFields = document.getElementById('desig-branch-fields');
    
    cCheck.onchange = () => { cFields.style.display = cCheck.checked ? 'block' : 'none'; };
    bCheck.onchange = () => { bFields.style.display = bCheck.checked ? 'block' : 'none'; };
    
    // Form submit handler
    document.getElementById('desig-form').onsubmit = async (e) => {
        e.preventDefault();
        const searchVal = document.getElementById('desig-search').value.trim().toLowerCase();
        
        // Find user by email or telox_id
        const user = users.find(u => 
            u.email.toLowerCase() === searchVal || 
            (u.telox_id && u.telox_id.toLowerCase() === searchVal)
        );
        
        if (!user) {
            showToast(isKo ? '해당 회원을 찾을 수 없습니다. 이메일이나 TeloX ID를 다시 확인하세요.' : 'Member not found. Please verify the Email or TeloX ID.');
            return;
        }
        
        const isCenter = cCheck.checked;
        const isBranch = bCheck.checked;
        const cName = document.getElementById('desig-center-name').value.trim();
        const bName = document.getElementById('desig-branch-name').value.trim();
        
        if (!isCenter && !isBranch) {
            showToast(isKo ? '최소 하나의 역할(센터장 또는 지사장)을 선택하세요.' : 'Please select at least one role to designate.');
            return;
        }
        if (isCenter && !cName) {
            showToast(isKo ? '센터 이름을 입력하세요.' : 'Please enter the center name.');
            return;
        }
        if (isBranch && !bName) {
            showToast(isKo ? '지사 이름을 입력하세요.' : 'Please enter the branch name.');
            return;
        }
        
        const payload = {
            is_center_role: isCenter,
            is_branch_role: isBranch,
            center: isCenter ? cName : (user.center || ''),
            branch: isBranch ? bName : (user.branch || ''),
            full_name: user.full_name,
            email: user.email,
            rank: user.rank,
            status: user.status,
            sponsor_id: user.sponsor_info || ''
        };
        
        try {
            await api.updateAdminUser(user.id, payload);
            showToast(isKo ? '새로운 역할 지정이 완료되었습니다.' : 'Designation updated successfully.');
            closeSubModal();
            // Re-render the admin modal list to show the new center/branch instantly!
            showAdminList('top_tiers');
        } catch (err) {
            showToast(err.message);
        }
    };
};

window.closeSubModal = function() {
    const sub = document.getElementById('designate-sub-modal');
    if (sub) {
        sub.remove();
    }
};

window.executeAdminAirdrop = async function() {
    const email = document.getElementById('airdrop-email').value.trim();
    const amount = document.getElementById('airdrop-amount').value.trim();
    const desc = document.getElementById('airdrop-desc').value.trim();
    const target = document.getElementById('airdrop-target-all').checked ? 'all' : 'single';
    const conductor = document.getElementById('airdrop-conductor') ? document.getElementById('airdrop-conductor').value.trim() : '';

    if (!amount) {
        alert(state.currentLang === 'ko' ? '수량을 입력해 주세요.' : 'Please enter an amount.');
        return;
    }
    if (target === 'single' && !email) {
        alert(state.currentLang === 'ko' ? '이메일을 입력해 주세요.' : 'Please enter an email.');
        return;
    }
    if (target === 'all' && !conductor) {
        alert(state.currentLang === 'ko' ? '진행자(컨덕터) 이메일을 입력해 주세요.' : 'Please enter the conductor email.');
        return;
    }

    try {
        const res = await api.adminAirdropCoins(email, amount, desc, target, conductor);
        if (target === 'all') {
            alert((state.currentLang === 'ko' ? '에어드랍 이벤트가 시작되었습니다! 인증 코드가 진행자에게 시스템 메시지로 전송되었습니다.\n\n진행자: ' : 'Airdrop event started! Auth code sent to the conductor via system message.\n\nConductor: ') + res.conductor_email + '\n' + (state.currentLang === 'ko' ? '인증 코드: ' : 'Auth Code: ') + res.auth_code + '\n' + (state.currentLang === 'ko' ? '10분 후 자동 종료됩니다. 이벤트 ID: ' : 'Auto-expires in 10 min. Event ID: ') + res.event_id);
        } else {
            alert((state.currentLang === 'ko' ? '성공적으로 완료되었습니다! 새 잔액: ' : 'Airdrop successful! New balance: ') + res.new_balance + ' Coins');
        }

        // Refresh journal view
        showAdminList('coin_airdrop');
    } catch(e) {
        alert('Error: ' + e.message);
        const btn = document.getElementById('airdrop-submit-btn');
        if (btn) {
            btn.disabled = false;
            btn.textContent = state.currentLang === 'ko' ? '에어드랍 실행' : 'Airdrop Now';
        }
    }
};

window.toggleAirdropTarget = function() {
    const all = document.getElementById('airdrop-target-all').checked;
    const emailWrap = document.getElementById('airdrop-email-wrap');
    const emailInput = document.getElementById('airdrop-email');
    const conductorWrap = document.getElementById('airdrop-conductor-wrap');
    const conductorInput = document.getElementById('airdrop-conductor');
    const info = document.getElementById('airdrop-event-info');
    if (emailWrap) emailWrap.style.display = all ? 'none' : '';
    if (emailInput) emailInput.required = !all;
    if (conductorWrap) conductorWrap.style.display = all ? '' : 'none';
    if (conductorInput) conductorInput.required = all;
    if (info) info.style.display = all ? '' : 'none';
};

window.showAdminAccountingReports = async function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-height:90vh; overflow-y:auto; width:95%; max-width:1100px; padding:20px; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px; box-shadow:0 10px 25px rgba(0,0,0,0.5);">
        <div style="display:flex; justify-content:space-between; align-items:center; position:sticky; top:-20px; background:var(--bg-secondary); padding:10px 0; z-index:100; border-bottom:1px solid var(--border-light);">
            <div>
                <h2 style="margin:0; font-size:1.4rem; color:white; font-weight:800; display:flex; align-items:center; gap:10px;">
                    📊 ${isKo ? '회계 장부 및 재무 보고서' : 'Accounting Journal & Reports'}
                </h2>
                <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:2px;">
                    ${isKo ? '각 주문 및 출금 거래의 수익 분배 현황 분석' : 'Analysis of revenue distribution across orders & payouts'}
                </div>
            </div>
            <button class="icon-btn" onclick="closeModal()" style="font-size:1.8rem; background:none; border:none; color:var(--text-secondary); cursor:pointer; padding:5px;">&times;</button>
        </div>
        <div id="reports-modal-content" style="margin-top:20px;">
            <div style="text-align:center; padding:40px; color:var(--text-secondary); font-size:0.9rem;">
                <span class="spinner" style="display:inline-block; width:20px; height:20px; border:2px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation:spin 1s linear infinite; margin-right:10px; vertical-align:middle;"></span>
                ${isKo ? '보고서 데이터를 불러오는 중...' : 'Loading report data...'}
            </div>
        </div>
    </div></div>`;
    m.classList.remove('hidden');

    try {
        const data = await api.getAdminReports();
        const content = document.getElementById('reports-modal-content');

        // Let's format helper
        const f = (val) => '$' + fmt(val || 0);

        // Build the HTML
        let html = `
            <!-- Top Summary cards for All-Time Running Totals -->
            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:15px; margin-bottom:25px;">
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">📦 ${isKo ? '누적 총 매출' : 'Total Sales'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:white; margin-top:5px;">${f(data.all_time.sales)}</div>
                </div>
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">🛠️ ${isKo ? '누적 매출 원가 (COGS 20%)' : 'Accumulated COGS (20%)'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:var(--accent-gold); margin-top:5px;">${f(data.all_time.cogs)}</div>
                </div>
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">📈 ${isKo ? '누적 기본 수익 (5%)' : 'Accumulated Profit (5%)'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:var(--accent-green); margin-top:5px;">${f(data.all_time.basic_profit)}</div>
                </div>
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">💸 ${isKo ? '누적 미지급 분배금 (회사 귀속)' : 'TeloX Allocation (Undistributed)'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:var(--accent-gold); margin-top:5px;">${f(data.all_time.telox_allocation)}</div>
                </div>
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">🏦 ${isKo ? '누적 출금 대행 수수료 (5%)' : 'Payout Admin Fees (5%)'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:var(--accent-green); margin-top:5px;">${f(data.all_time.payout_fees)}</div>
                </div>
                <div style="background:rgba(255,255,255,0.02); border:1px solid var(--border-light); padding:15px; border-radius:8px;">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">🧑‍💼 ${isKo ? '누적 센터 운영 수수료 (3%)' : 'Center Operational Costs (3%)'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:#e091ff; margin-top:5px;">${f(data.all_time.agent_op_fees)}</div>
                </div>
                <div style="background:rgba(255,183,77,0.08); border:1px solid rgba(255,183,77,0.3); padding:15px; border-radius:8px; box-shadow:0 4px 15px rgba(255,183,77,0.05);">
                    <div style="font-size:0.7rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px;">💰 ${isKo ? '총 회원 지갑 잔액 (지사장 제외)' : 'Total Members Wallet Balance'}</div>
                    <div style="font-size:1.3rem; font-weight:800; color:#ffb74d; margin-top:5px;">${f(data.total_member_wallet_balance)}</div>
                </div>
            </div>
            
            <!-- Admin Reports Downloads -->
            <div style="display:flex; flex-wrap:wrap; gap:12px; margin-bottom:25px; padding:15px; background:rgba(255,215,0,0.05); border:1px solid rgba(255,215,0,0.15); border-radius:10px; align-items:center;">
                <div style="font-size:0.8rem; font-weight:700; color:var(--accent-gold); display:flex; align-items:center; gap:6px;">
                    📁 <span>${isKo ? '다운로드 가능 보고서:' : 'Available Reports:'}</span>
                </div>
                <a href="/static/small_purchasers_report.pdf" target="_blank" class="btn-primary" style="padding:8px 16px; font-size:0.75rem; text-decoration:none; display:inline-flex; align-items:center; gap:6px; font-weight:700; border-radius:6px; cursor:pointer;">
                    📄 ${isKo ? '소액 구매자 보고서 (PDF)' : 'Small Purchasers Report (PDF)'}
                </a>
                <a href="/static/small_purchasers_report.md" target="_blank" class="btn-outline" style="padding:8px 16px; font-size:0.75rem; text-decoration:none; display:inline-flex; align-items:center; gap:6px; font-weight:600; border-radius:6px; cursor:pointer; background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.1); color:white;">
                    📝 ${isKo ? '마크다운 원본 (MD)' : 'Markdown Source (MD)'}
                </a>
            </div>

            <!-- Side-by-Side Comparison Journal Table -->
            <div style="overflow-x:auto; background:rgba(0,0,0,0.1); border-radius:8px; border:1px solid var(--border-light); margin-bottom:20px;">
                <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.8rem;">
                    <thead>
                        <tr style="background:rgba(255,255,255,0.04); border-bottom:1px solid var(--border-light); color:white;">
                            <th style="padding:12px; font-weight:700; min-width:180px;">${isKo ? '재무 지표' : 'Financial Metric'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right;">${isKo ? '일간 (금일)' : 'Daily (Today)'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right;">${isKo ? '주간 (월~)' : 'Weekly (Mon~)'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right;">${isKo ? '월간' : 'Monthly'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right;">${isKo ? '분기' : 'Quarterly'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right;">${isKo ? '연도 누적 (YTD)' : 'Year to Date (YTD)'}</th>
                            <th style="padding:12px; font-weight:700; text-align:right; color:var(--accent-gold);">${isKo ? '전체 누적' : 'All-Time Running'}</th>
                        </tr>
                    </thead>
                    <tbody>
                        <!-- Group 1: Sales Revenue -->
                        <tr style="border-bottom:1px solid var(--border-light); background:rgba(255,255,255,0.01);">
                            <td style="padding:12px; font-weight:700; color:white;">📦 ${isKo ? '총 매출액 (주문 완료)' : 'Total Sales (Completed)'}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.daily.sales)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.weekly.sales)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.monthly.sales)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.quarterly.sales)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.ytd.sales)}</td>
                            <td style="padding:12px; text-align:right; font-weight:700; color:var(--accent-gold);">${f(data.all_time.sales)}</td>
                        </tr>
                        <!-- Group 2: COGS & Profit -->
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--text-secondary);">└ 🛠️ ${isKo ? '매출 원가 (COGS - 20%)' : 'Cost of Goods Sold (COGS - 20%)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.daily.cogs)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.weekly.cogs)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.monthly.cogs)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.quarterly.cogs)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.ytd.cogs)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--text-secondary);">${f(data.all_time.cogs)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--accent-green); font-weight:600;">└ 📈 ${isKo ? '회사 기본 순익 (5%)' : 'Company Basic Profit (5%)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.daily.basic_profit)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.weekly.basic_profit)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.monthly.basic_profit)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.quarterly.basic_profit)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.ytd.basic_profit)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--accent-green);">${f(data.all_time.basic_profit)}</td>
                        </tr>
                        <!-- Group 3: Allocations -->
                        <tr style="border-bottom:1px solid var(--border-light); background:rgba(255,255,255,0.01);">
                            <td style="padding:12px; color:white; font-weight:600;">💸 ${isKo ? '마케팅 분배 재원 (75%)' : 'Marketing Allocation (75%)'}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.daily.sales * 0.75)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.weekly.sales * 0.75)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.monthly.sales * 0.75)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.quarterly.sales * 0.75)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.ytd.sales * 0.75)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.all_time.sales * 0.75)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--text-secondary);">└ 👥 ${isKo ? '실제 지급된 보상/수당' : 'Actual Distributed Payouts'}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.daily.distributed)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.weekly.distributed)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.monthly.distributed)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.quarterly.distributed)}</td>
                            <td style="padding:12px; text-align:right; color:var(--text-secondary);">${f(data.ytd.distributed)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--text-secondary);">${f(data.all_time.distributed)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--accent-gold); font-weight:600;">└ 🎖️ ${isKo ? '미지급 분배잔액 (회사 귀속)' : 'Undistributed Allocation (TeloX)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-gold);">${f(data.daily.telox_allocation)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-gold);">${f(data.weekly.telox_allocation)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-gold);">${f(data.monthly.telox_allocation)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-gold);">${f(data.quarterly.telox_allocation)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-gold);">${f(data.ytd.telox_allocation)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--accent-gold);">${f(data.all_time.telox_allocation)}</td>
                        </tr>
                        <!-- Group 4: Payouts & Fees -->
                        <tr style="border-bottom:1px solid var(--border-light); background:rgba(255,255,255,0.01);">
                            <td style="padding:12px; color:white; font-weight:600;">🏦 ${isKo ? '승인된 출금액 (Gross)' : 'Approved Payouts (Gross)'}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.daily.payouts)} <span style="font-size:0.65rem; color:var(--text-secondary);">(${data.daily.payouts_count})</span></td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.weekly.payouts)} <span style="font-size:0.65rem; color:var(--text-secondary);">(${data.weekly.payouts_count})</span></td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.monthly.payouts)} <span style="font-size:0.65rem; color:var(--text-secondary);">(${data.monthly.payouts_count})</span></td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.quarterly.payouts)} <span style="font-size:0.65rem; color:var(--text-secondary);">(${data.quarterly.payouts_count})</span></td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.ytd.payouts)} <span style="font-size:0.65rem; color:var(--text-secondary);">(${data.ytd.payouts_count})</span></td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.all_time.payouts)} <span style="font-size:0.65rem; color:var(--accent-gold);">(${data.all_time.payouts_count})</span></td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--accent-green); font-weight:600;">└ 🏦 ${isKo ? '출금 대행 수수료 (5%)' : 'Payout Admin Fee (5%)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.daily.payout_fees)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.weekly.payout_fees)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.monthly.payout_fees)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.quarterly.payout_fees)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.ytd.payout_fees)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--accent-green);">${f(data.all_time.payout_fees)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:#e091ff; font-weight:600;">└ 🧑‍💼 ${isKo ? '센터 운영 수수료 (3%)' : 'Center Operational Cost (3%)'}</td>
                            <td style="padding:12px; text-align:right; color:#e091ff;">${f(data.daily.agent_op_fees)}</td>
                            <td style="padding:12px; text-align:right; color:#e091ff;">${f(data.weekly.agent_op_fees)}</td>
                            <td style="padding:12px; text-align:right; color:#e091ff;">${f(data.monthly.agent_op_fees)}</td>
                            <td style="padding:12px; text-align:right; color:#e091ff;">${f(data.quarterly.agent_op_fees)}</td>
                            <td style="padding:12px; text-align:right; color:#e091ff;">${f(data.ytd.agent_op_fees)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:#e091ff;">${f(data.all_time.agent_op_fees)}</td>
                        </tr>
                        <!-- Group 4b: USDT On-chain Withdrawals -->
                        <tr style="border-bottom:1px solid var(--border-light); background:rgba(255,255,255,0.01);">
                            <td style="padding:12px; color:white; font-weight:600;">⚡ ${isKo ? 'USDT 온체인 출금 수수료 총액' : 'USDT On-chain Fees Collected'}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.daily.usdt_withdrawal_fees)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.weekly.usdt_withdrawal_fees)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.monthly.usdt_withdrawal_fees)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.quarterly.usdt_withdrawal_fees)}</td>
                            <td style="padding:12px; text-align:right; color:white;">${f(data.ytd.usdt_withdrawal_fees)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:white;">${f(data.all_time.usdt_withdrawal_fees)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--accent-red);">└ ⛽ ${isKo ? '추정 TRX 가스비 지출 (1/3)' : 'Estimated TRX Gas Spent (1/3)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-red);">${f(data.daily.estimated_trx_gas_cost)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-red);">${f(data.weekly.estimated_trx_gas_cost)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-red);">${f(data.monthly.estimated_trx_gas_cost)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-red);">${f(data.quarterly.estimated_trx_gas_cost)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-red);">${f(data.ytd.estimated_trx_gas_cost)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--accent-red);">${f(data.all_time.estimated_trx_gas_cost)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid var(--border-light);">
                            <td style="padding:12px; color:var(--accent-green); font-weight:600;">└ 🪙 ${isKo ? 'TeloX 순수 수수료 수입 (2/3)' : 'TeloX Net Fee Income (2/3)'}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.daily.telox_usdt_net_income)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.weekly.telox_usdt_net_income)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.monthly.telox_usdt_net_income)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.quarterly.telox_usdt_net_income)}</td>
                            <td style="padding:12px; text-align:right; color:var(--accent-green);">${f(data.ytd.telox_usdt_net_income)}</td>
                            <td style="padding:12px; text-align:right; font-weight:600; color:var(--accent-green);">${f(data.all_time.telox_usdt_net_income)}</td>
                        </tr>
                <tr style="border-bottom:1px solid var(--border-light); background:rgba(255,183,77,0.02);">
                    <td style="padding:12px; color:#ffb74d; font-weight:700;">💰 ${isKo ? '총 회원 지갑 잔액 (지사장 제외)' : 'Total Members Wallet Balance (excl. Branch)'}</td>
                    <td style="padding:12px; text-align:right; font-weight:800; color:#ffb74d;">${f(data.total_member_wallet_balance)}</td>
                    <td style="padding:12px; text-align:right; color:var(--text-secondary); font-style:italic;">${isKo ? '실시간' : 'Running'}</td>
                    <td style="padding:12px; text-align:right; color:var(--text-secondary); font-style:italic;">${isKo ? '실시간' : 'Running'}</td>
                    <td style="padding:12px; text-align:right; color:var(--text-secondary); font-style:italic;">${isKo ? '실시간' : 'Running'}</td>
                    <td style="padding:12px; text-align:right; color:var(--text-secondary); font-style:italic;">${isKo ? '실시간' : 'Running'}</td>
                    <td style="padding:12px; text-align:right; font-weight:800; color:#ffb74d;">${f(data.total_member_wallet_balance)}</td>
                </tr>
                <!-- Group 5: Net Intake -->
                        <tr style="background:rgba(76,175,80,0.1); border-bottom:2px solid var(--accent-green);">
                            <td style="padding:12px; font-weight:800; color:var(--accent-green); font-size:0.85rem;">🏛️ ${isKo ? '회사 순수 수입 합계' : 'Net Company Revenue Intake'}</td>
                            <td style="padding:12px; text-align:right; font-weight:800; color:var(--accent-green); font-size:0.85rem;">${f(data.daily.net_company_intake)}</td>
                            <td style="padding:12px; text-align:right; font-weight:800; color:var(--accent-green); font-size:0.85rem;">${f(data.weekly.net_company_intake)}</td>
                            <td style="padding:12px; text-align:right; font-weight:800; color:var(--accent-green); font-size:0.85rem;">${f(data.monthly.net_company_intake)}</td>
                            <td style="padding:12px; text-align:right; font-weight:800; color:var(--accent-green); font-size:0.85rem;">${f(data.quarterly.net_company_intake)}</td>
                            <td style="padding:12px; text-align:right; font-weight:800; color:var(--accent-green); font-size:0.85rem;">${f(data.ytd.net_company_intake)}</td>
                            <td style="padding:12px; text-align:right; font-weight:900; color:var(--accent-green); font-size:0.9rem;">${f(data.all_time.net_company_intake)}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
            
            <div style="background:rgba(255,255,255,0.01); border:1px solid var(--border-light); padding:15px; border-radius:8px; font-size:0.75rem; color:var(--text-secondary); line-height:1.5;">
                <strong>💡 ${isKo ? '회계 처리 가이드' : 'Accounting & Reconciliation Guide'}</strong><br/>
                • <strong>${isKo ? '매출 분배 공식' : 'Revenue Distribution formula'}</strong>: 20% ${isKo ? '원가' : 'COGS'}, 5% ${isKo ? '본사 기본 마진' : 'Basic Margin'}, 75% ${isKo ? '마케팅 분배 재원' : 'Marketing Allocation'}.<br/>
                • <strong>${isKo ? '미지급 분배잔액 (TeloX)' : 'Undistributed Allocation (TeloX)'}</strong>: ${isKo ? '마케팅 분배 재원(75%) 중 upline 회원 자격(추천 수당 등)이 충족되지 않거나, 해당 직급자가 없어 미지급된 직급 수당(1 Star ~ Globalist) 잔액이며, 최종적으로 본사(TeloX 지사장 계정)에 귀속됩니다.' : 'Portion of marketing allocation (75%) not paid to members due to lack of sponsor/unqualified status, as well as unallocated ranker bonuses for ranks with no qualified members, which go directly to the Company (TeloX).'}<br/>
                • <strong>${isKo ? '출금 대행 수수료 (5%)' : 'Payout Admin Fee (5%)'}</strong>: ${isKo ? '회원들의 출금 요청 승인 시 공제되는 5%의 관리 수수료 누적액입니다.' : 'Accumulated 5% administration fee deducted upon approving member payout requests.'}<br/>
                • <strong>${isKo ? '센터 운영 수수료 (3%)' : 'Center Operational Cost (3%)'}</strong>: ${isKo ? '출금 요청 승인 시 소속 센터장에 지급되는 3%의 센터 운영 수수료 누적액입니다.' : 'Accumulated 3% center operational cost allocated to the member\'s Center Head upon processing member payout requests.'}<br/>
                • <strong>${isKo ? '회사 순수 수입 합계' : 'Net Company Revenue Intake'}</strong>: ${isKo ? '기본 수익(5%) + 미지급 분배잔액(TeloX) + 출금 대행 수수료(5%) + 센터 운영 수수료(3%) + USDT 순수 수수료 수입(2/3)' : 'Basic Profit (5%) + Undistributed TeloX Allocation + Payout Admin Fees (5%) + Center Operational Costs (3%) + TeloX Net USDT Fee Income (2/3)'}.<br/>
                • <strong>${isKo ? '총 회원 지갑 잔액 (지사장 제외)' : 'Total Members Wallet Balance'}</strong>: ${isKo ? '지사장을 제외한 모든 일반 회원의 현재 지갑 잔액 합계로, 향후 잠재적인 출금 지급 대비용 실시간 기준값입니다.' : 'Sum of current wallet balances for all active members (excluding the Branch Head), representing the total liability ready for potential payout requests.'}
            </div>
        `;

        content.innerHTML = html;
    } catch(e) {
        console.error('Reports modal error:', e);
        document.getElementById('reports-modal-content').innerHTML = `<div style="color:var(--accent-red); text-align:center; padding:20px;">
            Failed to load report data: ${e.message}
        </div>`;
    }
};


window.openManualPayoutModal = function(userId) {
    const u = (window.adminUsersMap && window.adminUsersMap[userId]) || {};
    const isKo = state.currentLang === 'ko';
    
    // Create and append the sub-modal to body
    const sub = document.createElement('div');
    sub.id = 'manual-payout-sub-modal';
    sub.innerHTML = `
    <div class="modal-backdrop" style="z-index: 10000;">
        <div class="modal-content" style="max-width:550px; max-height:85vh; overflow-y:auto; padding:20px; position:relative; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px; box-shadow:0 10px 30px rgba(0,0,0,0.5);">
            <h2 style="font-size:1.2rem; font-weight:800; margin-bottom:15px; color:var(--accent-gold); display:flex; align-items:center; gap:8px;">
                💸 ${isKo ? '수동 출금 처리' : 'Manual Payout Execution'}
            </h2>
            <div style="background:var(--bg-primary); padding:12px; border-radius:8px; margin-bottom:20px; border:1px solid var(--border-light); font-size:0.8rem; line-height:1.5;">
                <div><strong>${isKo ? '회원명' : 'Member'}:</strong> ${u.full_name || 'No Name'} (${u.email})</div>
                <div><strong>${isKo ? 'TeloX ID' : 'TeloX ID'}:</strong> ${u.telox_id || '-'}</div>
                <div><strong>${isKo ? '소속 센터/지사' : 'Center/Branch'}:</strong> ${u.center || '-'}/${u.branch || '-'}</div>
                <div style="margin-top:6px; font-weight:700; color:var(--accent-green);">
                    ${isKo ? '현재 지갑 잔액' : 'Current Wallet Balance'}: $${fmt(u.cash_wallet)}
                </div>
            </div>
            
            <form id="manual-payout-form">
                <div style="margin-bottom:15px;">
                    <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                        ${isKo ? '출금 방식' : 'Payout Type'}
                    </label>
                    <select id="mp-type" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        <option value="fixed">${isKo ? '지정 금액 출금' : 'Fixed Payout Amount'}</option>
                        <option value="all">${isKo ? '지갑 전액 출금 (잔액 0원 처리)' : 'Full Wallet Balance (To Zero)'}</option>
                    </select>
                </div>
                
                <!-- Fixed Payout Fields -->
                <div id="mp-fixed-fields">
                    <div style="margin-bottom:15px;">
                        <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                            ${isKo ? '지급할 실수령액 (Net Amount)' : 'Net Payout Amount'} ($)
                        </label>
                        <input type="number" id="mp-net-amount" value="1000.00" step="0.01" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                    </div>
                    
                    <div style="display:grid; grid-template-columns: 1fr 1fr; gap:15px; margin-bottom:15px;">
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '지사장 수수료 %' : 'Branch Head Fee %'}
                            </label>
                            <input type="number" id="mp-branch-pct" value="5.0" step="0.1" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '지사장 수수료 금액 ($)' : 'Branch Head Fee ($)'}
                            </label>
                            <input type="number" id="mp-branch-amount" value="50.00" step="0.01" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                    </div>
                    
                    <div style="display:grid; grid-template-columns: 1fr 1fr; gap:15px; margin-bottom:15px;">
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '센터장 수수료 %' : 'Center Head Fee %'}
                            </label>
                            <input type="number" id="mp-center-pct" value="3.0" step="0.1" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '센터장 수수료 금액 ($)' : 'Center Head Fee ($)'}
                            </label>
                            <input type="number" id="mp-center-amount" value="30.00" step="0.01" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                    </div>
                </div>
                
                <!-- Full Balance Fields -->
                <div id="mp-all-fields" style="display:none;">
                    <div style="display:grid; grid-template-columns: 1fr 1fr; gap:15px; margin-bottom:15px;">
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '지사장 수수료 %' : 'Branch Head Fee %'}
                            </label>
                            <input type="number" id="mp-branch-pct-all" value="5.0" step="0.1" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                        <div>
                            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                                ${isKo ? '센터장 수수료 %' : 'Center Head Fee %'}
                            </label>
                            <input type="number" id="mp-center-pct-all" value="3.0" step="0.1" style="width:100%; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
                        </div>
                    </div>
                </div>
                
                <!-- Real-time calculation preview -->
                <div style="background:rgba(255,215,0,0.05); border:1px solid rgba(255,215,0,0.2); padding:12px; border-radius:8px; margin-bottom:15px; font-size:0.8rem; line-height:1.6;">
                    <div style="font-weight:700; color:var(--accent-gold); margin-bottom:5px;">📊 ${isKo ? '예상 출금 계산 내역' : 'Real-time Calculation Summary'}</div>
                    <div style="display:flex; justify-content:space-between;">
                        <span>${isKo ? '실수령액 (Net)' : 'Net Paid'}:</span>
                        <span id="preview-net" style="font-weight:700;">$0.00</span>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span>${isKo ? '지사장 수수료 (Branch Fee)' : 'Branch Head Fee'}:</span>
                        <span id="preview-branch" style="color:var(--text-secondary);">$0.00</span>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span>${isKo ? '센터장 수수료 (Center Fee)' : 'Center Head Fee'}:</span>
                        <span id="preview-center" style="color:var(--text-secondary);">$0.00</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; border-top:1px solid var(--border-light); margin-top:5px; padding-top:5px; font-weight:700;">
                        <span>${isKo ? '총 지갑 차감액 (Gross)' : 'Gross Deducted'}:</span>
                        <span id="preview-gross" style="color:var(--accent-red);">$0.00</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-weight:700;">
                        <span>${isKo ? '출금 후 지갑 잔액' : 'Wallet After Payout'}:</span>
                        <span id="preview-after" style="color:var(--accent-green); font-weight:800;">$0.00</span>
                    </div>
                </div>

                <div style="margin-bottom:15px;">
                    <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:6px;">
                        ${isKo ? '회계 적요 및 관리자 비고 (필수)' : 'Accounting Remarks & Audit Notes (Required)'}
                    </label>
                    <textarea id="mp-notes" required style="width:100%; height:60px; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-size:0.8rem;" placeholder="e.g. 5% Branch and 10% Center special fee split"></textarea>
                </div>
                
                <div style="display:flex; gap:10px; margin-top:20px;">
                    <button type="submit" class="btn-primary" style="flex:2; padding:12px;">${isKo ? '출금 실행하기' : 'Execute Payout'}</button>
                    <button type="button" class="btn-outline" style="flex:1; padding:12px;" onclick="closeManualPayoutModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
            </form>
            <button class="modal-close" onclick="closeManualPayoutModal()">&times;</button>
        </div>
    </div>`;
    
    document.body.appendChild(sub);

    // Remove redunant line setting innerHTML again since we already set it dynamically above

    const typeSelect = document.getElementById('mp-type');
    const fixedFields = document.getElementById('mp-fixed-fields');
    const allFields = document.getElementById('mp-all-fields');

    const netInput = document.getElementById('mp-net-amount');
    
    const branchPctInput = document.getElementById('mp-branch-pct');
    const branchAmtInput = document.getElementById('mp-branch-amount');
    const centerPctInput = document.getElementById('mp-center-pct');
    const centerAmtInput = document.getElementById('mp-center-amount');

    const branchPctAllInput = document.getElementById('mp-branch-pct-all');
    const centerPctAllInput = document.getElementById('mp-center-pct-all');

    const previewNet = document.getElementById('preview-net');
    const previewBranch = document.getElementById('preview-branch');
    const previewCenter = document.getElementById('preview-center');
    const previewGross = document.getElementById('preview-gross');
    const previewAfter = document.getElementById('preview-after');

    const wallet = parseFloat(u.cash_wallet || 0);

    function calculate() {
        const type = typeSelect.value;
        let net = 0;
        let branchFee = 0;
        let centerFee = 0;
        let gross = 0;

        if (type === 'all') {
            gross = wallet;
            const bPct = parseFloat(branchPctAllInput.value || 0);
            const cPct = parseFloat(centerPctAllInput.value || 0);
            branchFee = Math.round(gross * (bPct / 100) * 100) / 100;
            centerFee = Math.round(gross * (cPct / 100) * 100) / 100;
            net = Math.max(0, Math.round((gross - branchFee - centerFee) * 100) / 100);
        } else {
            net = parseFloat(netInput.value || 0);
            branchFee = parseFloat(branchAmtInput.value || 0);
            centerFee = parseFloat(centerAmtInput.value || 0);
            gross = Math.round((net + branchFee + centerFee) * 100) / 100;
        }

        const afterWallet = Math.round((wallet - gross) * 100) / 100;

        previewNet.textContent = `$` + fmt(net);
        previewBranch.textContent = `$` + fmt(branchFee);
        previewCenter.textContent = `$` + fmt(centerFee);
        previewGross.textContent = `$` + fmt(gross);
        previewAfter.textContent = `$` + fmt(afterWallet);
        if (afterWallet < 0) {
            previewAfter.style.color = 'var(--accent-red)';
        } else {
            previewAfter.style.color = 'var(--accent-green)';
        }
    }

    typeSelect.onchange = () => {
        if (typeSelect.value === 'all') {
            fixedFields.style.display = 'none';
            allFields.style.display = 'block';
        } else {
            fixedFields.style.display = 'block';
            allFields.style.display = 'none';
        }
        calculate();
    };

    // Auto-update amounts based on percentage inputs for fixed type
    netInput.oninput = () => {
        const net = parseFloat(netInput.value || 0);
        const bPct = parseFloat(branchPctInput.value || 0);
        const cPct = parseFloat(centerPctInput.value || 0);
        branchAmtInput.value = (Math.round(net * (bPct / 100) * 100) / 100).toFixed(2);
        centerAmtInput.value = (Math.round(net * (cPct / 100) * 100) / 100).toFixed(2);
        calculate();
    };

    branchPctInput.oninput = () => {
        const net = parseFloat(netInput.value || 0);
        const bPct = parseFloat(branchPctInput.value || 0);
        branchAmtInput.value = (Math.round(net * (bPct / 100) * 100) / 100).toFixed(2);
        calculate();
    };

    centerPctInput.oninput = () => {
        const net = parseFloat(netInput.value || 0);
        const cPct = parseFloat(centerPctInput.value || 0);
        centerAmtInput.value = (Math.round(net * (cPct / 100) * 100) / 100).toFixed(2);
        calculate();
    };

    // Manual amount updates (which don't change percentages automatically, but let admin customize them)
    branchAmtInput.oninput = calculate;
    centerAmtInput.oninput = calculate;
    
    branchPctAllInput.oninput = calculate;
    centerPctAllInput.oninput = calculate;

    // Initial run
    calculate();

    // Form submit handler
    document.getElementById('manual-payout-form').onsubmit = async (e) => {
        e.preventDefault();
        const type = typeSelect.value;
        const notes = document.getElementById('mp-notes').value.trim();

        if (!notes) {
            showToast(isKo ? '회계 적요 및 관리자 비고를 입력해 주세요.' : 'Please enter accounting remarks.');
            return;
        }

        let payload = {
            member_id: u.id,
            payout_type: type,
            notes: notes
        };

        if (type === 'all') {
            payload.branch_fee_pct = parseFloat(branchPctAllInput.value || 0);
            payload.center_fee_pct = parseFloat(centerPctAllInput.value || 0);
        } else {
            payload.net_amount = parseFloat(netInput.value || 0);
            payload.branch_fee_amount = parseFloat(branchAmtInput.value || 0);
            payload.center_fee_amount = parseFloat(centerAmtInput.value || 0);
        }

        try {
            const res = await api.processManualPayout(payload);
            showToast(isKo ? `${res.member_name}의 수동 출금이 완료되었습니다. (총 차감: $${res.gross_amount})` : `Manual payout executed successfully for ${res.member_name} (Gross Deducted: $${res.gross_amount})`);
            closeManualPayoutModal();
            // Re-render user management list to show updated balance instantly
            showAdminList('users');
        } catch (err) {
            showToast(err.message);
        }
    };
};

window.closeManualPayoutModal = function() {
    const sub = document.getElementById('manual-payout-sub-modal');
    if (sub) {
        sub.remove();
    }
};

window.toggleAdminGuide = function(id) {
    const body = document.getElementById(id + '-body');
    const icon = document.getElementById(id + '-icon');
    if (body.style.display === 'none' || !body.style.display) {
        body.style.display = 'block';
        icon.style.transform = 'rotate(90deg)';
    } else {
        body.style.display = 'none';
        icon.style.transform = 'rotate(0deg)';
    }
};

window.triggerUserSearch = function() {
    const searchInput = document.getElementById('user-search-input-users') || document.getElementById('user-search-input-top-tiers');
    const q = searchInput ? searchInput.value.toLowerCase().trim() : '';
    const showOnlyRequested = document.getElementById('wallet-request-filter') ? document.getElementById('wallet-request-filter').checked : false;
    const MAX_SHOWN = 100;
    const searching = q.length > 0 || showOnlyRequested;
    const rows = document.querySelectorAll('.user-row');
    rows.forEach(row => {
        const idx = parseInt(row.getAttribute('data-user-idx') || '0', 10);
        const name = row.querySelector('.user-searchable-name').textContent.toLowerCase();
        const details = row.querySelector('.user-searchable-details').textContent.toLowerCase();
        const isRequested = row.innerHTML.includes('USDT Wallet Requested');
        
        const matchesQuery = name.includes(q) || details.includes(q);
        const matchesFilter = !showOnlyRequested || isRequested;
        const withinCap = idx < MAX_SHOWN;
        
        if (matchesQuery && matchesFilter && (withinCap || searching)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
};

window.filterWalletRequestsOnly = function() {
    const filterCheckbox = document.getElementById('wallet-request-filter');
    if (filterCheckbox) {
        filterCheckbox.checked = true;
        triggerUserSearch();
    }
};

window.filterOrders = function(status) {
    const rows = document.querySelectorAll('.order-row');
    rows.forEach(row => {
        if (status === 'ALL' || row.dataset.status === status) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
    // Update active tab styling
    document.querySelectorAll('.order-filter-btn').forEach(btn => {
        if (btn.dataset.filter === status) {
            btn.style.background = 'var(--accent-blue)';
            btn.style.color = 'white';
            btn.style.border = '1px solid var(--accent-blue)';
        } else {
            btn.style.background = 'transparent';
            btn.style.border = '1px solid var(--border-light)';
            btn.style.color = 'var(--text-secondary)';
        }
    });
};



window.showAdminUsdtWithdrawals = async function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = '<div class="modal-backdrop"><div class="modal-content" style="max-height:85vh; overflow-y:auto; width:95%; max-width:1080px; padding:15px;"><h2>' + (isKo ? 'USDT 온체인 출금 관리' : 'USDT On-chain Withdrawals') + '</h2><div id="usdt-withdrawals-content">Loading...</div><button class="modal-close" onclick="closeModal()">&times;</button></div></div>';
    m.classList.remove('hidden');
    const content = document.getElementById('usdt-withdrawals-content');
    try {
        const data = await api.adminGetUsdtWithdrawals();
        if (!data || data.length === 0) {
            content.innerHTML = '<p style="color:var(--text-secondary);text-align:center;padding:40px;">' + (isKo ? '\ucd9c\uae08 \uc694\uccad\uc774 \uc5c6\uc2b5\ub2c8\ub2e4.' : 'No withdrawal requests.') + '</p>';
            return;
        }
        const pendingCount = data.filter(w => w.status === 'pending').length;
        const completedCount = data.filter(w => w.status === 'completed').length;
        let html = '<div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:12px; font-size:0.75rem;">'
            + '<span style="background:rgba(255,255,255,0.05); border:1px solid var(--border-light); padding:4px 10px; border-radius:6px;">' + (isKo ? '전체' : 'Total') + ': <strong>' + data.length + '</strong></span>'
            + '<span style="background:rgba(234,179,8,0.1); border:1px solid rgba(234,179,8,0.35); padding:4px 10px; border-radius:6px; color:var(--accent-gold);">' + (isKo ? '대기' : 'Pending') + ': <strong>' + pendingCount + '</strong></span>'
            + '<span style="background:rgba(34,197,94,0.1); border:1px solid rgba(34,197,94,0.35); padding:4px 10px; border-radius:6px; color:var(--accent-green);">' + (isKo ? '완료' : 'Completed') + ': <strong>' + completedCount + '</strong></span>'
            + '</div>';
        html += '<table style="width:100%;border-collapse:collapse;font-size:0.8rem;"><tr style="border-bottom:1px solid var(--border-light);color:var(--text-secondary);"><th style="padding:8px;text-align:left;">' + (isKo ? '회원' : 'User') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '금액' : 'Amount') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '네트워크' : 'Network') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '받을 주소' : 'To') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '트랜잭션 해시' : 'TX Hash') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '상태' : 'Status') + '</th><th style="padding:8px;text-align:left;">' + (isKo ? '요청 일시' : 'Requested') + '</th><th style="padding:8px;text-align:right;">' + (isKo ? '작업' : 'Actions') + '</th></tr>';
        data.forEach(w => {
            const isBep20 = (w.to_address || '').indexOf('0x') === 0;
            const netLabel = isBep20 ? 'BEP-20' : 'TRC-20';
            const netBadgeStyle = isBep20
                ? 'background:rgba(240,185,11,0.15); color:#F0B90B; border:1px solid rgba(240,185,11,0.4);'
                : 'background:rgba(199,139,74,0.15); color:#c78b4a; border:1px solid rgba(199,139,74,0.4);';
            const statusColor = w.status === 'pending' ? 'var(--accent-gold)' : w.status === 'completed' ? 'var(--accent-green)' : 'var(--accent-red)';
            const realHash = w.tx_hash && w.tx_hash !== 'pending_trx' ? w.tx_hash : '';
            const explorerUrl = realHash ? (isBep20 ? 'https://bscscan.com/tx/' + realHash : 'https://tronscan.org/#/transaction/' + realHash) : '';
            const shortHash = realHash ? realHash.slice(0, 10) + '…' + realHash.slice(-6) : '';

            let statusHtml = '<span style="font-weight:700; color:' + statusColor + ';">' + String(w.status || '').toUpperCase() + '</span>';
            if (w.status === 'completed' && w.tx_hash === 'pending_trx') {
                statusHtml += ' <span style="background:var(--accent-red); color:white; font-size:0.65rem; padding:2px 6px; border-radius:4px; margin-left:4px; font-weight:700; display:inline-block; margin-top:2px;">TRX FUEL NEEDED</span>';
            }

            let actionsHtml = '';
            if (w.status === 'pending') {
                actionsHtml += '<button class="btn-primary" style="padding:4px 8px;font-size:0.7rem;margin-right:4px;" onclick="adminProcessUsdtWithdrawal(\'' + w.id + '\',\'approve\')">Approve</button>';
                actionsHtml += '<button class="btn-outline" style="padding:4px 8px;font-size:0.7rem;border:1px solid var(--accent-red);color:var(--accent-red);" onclick="adminProcessUsdtWithdrawal(\'' + w.id + '\',\'reject\')">Reject</button>';
            } else if (w.status === 'completed' && w.tx_hash === 'pending_trx') {
                actionsHtml += '<button class="btn-primary" style="padding:4px 8px;font-size:0.7rem;background:var(--accent-gold);border:none;color:white;" onclick="adminSetWithdrawalHash(\'' + w.id + '\')">' + (isKo ? '해시 등록' : 'Set Hash') + '</button>';
            }

            const requestedAt = w.created_at ? new Date(w.created_at).toLocaleString() : '-';

            html += '<tr style="border-bottom:1px solid rgba(255,255,255,0.04);">'
                + '<td style="padding:8px;"><div style="font-weight:600;">' + (w.full_name || 'N/A') + '</div><div style="font-size:0.7rem;color:var(--text-secondary);">' + (w.user_email || '') + '</div></td>'
                + '<td style="padding:8px;font-weight:700;">$' + (w.amount || 0).toFixed(2) + '<div style="font-size:0.65rem;color:var(--text-secondary);font-weight:400;">+' + (w.fee || 0).toFixed(2) + ' fee · $' + ((w.amount || 0) + (w.fee || 0)).toFixed(2) + ' ' + (isKo ? '총액' : 'gross') + '</div></td>'
                + '<td style="padding:8px;"><span style="font-size:0.62rem; font-weight:700; padding:2px 7px; border-radius:10px; white-space:nowrap;' + netBadgeStyle + '">' + netLabel + '</span></td>'
                + '<td style="padding:8px;font-size:0.68rem;word-break:break-all;max-width:150px;font-family:monospace;" title="' + (w.to_address || '') + '">' + (w.to_address || '') + '</td>'
                + '<td style="padding:8px;font-size:0.7rem;">' + (realHash
                    ? '<a href="' + explorerUrl + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:600; text-decoration:none; font-family:monospace;" title="' + realHash + '">🔍 ' + shortHash + '</a>'
                    : '<span style="color:var(--text-secondary);">—</span>') + '</td>'
                + '<td style="padding:8px;white-space:nowrap;">' + statusHtml + '</td>'
                + '<td style="padding:8px;font-size:0.7rem;color:var(--text-secondary);white-space:nowrap;">' + requestedAt + '</td>'
                + '<td style="padding:8px;text-align:right;white-space:nowrap;">' + (actionsHtml || '<span style="color:var(--text-secondary);">—</span>') + '</td>'
                + '</tr>';
        });
        html += '</table>';
        content.innerHTML = html;
    } catch (e) {
        content.innerHTML = '<p style="color:var(--accent-red);">' + e.message + '</p>';
    }
};

window.adminSetWithdrawalHash = async function(txId) {
    const isKo = state.currentLang === 'ko';
    const txHash = prompt(isKo ? '이 출금 건의 실제 온체인 트랜잭션 해시를 입력해주세요:' : 'Please enter the real on-chain transaction hash for this withdrawal:');
    if (!txHash || !txHash.trim()) return;
    try {
        await apiCall('/api/admin/usdt-withdrawals/' + txId + '/set-hash', 'POST', { tx_hash: txHash.trim() });
        showToast(isKo ? '해시가 성공적으로 등록되었습니다.' : 'Transaction hash updated successfully.');
        if (document.getElementById('usdt-withdrawals-content')) {
            showAdminUsdtWithdrawals();
        }
    } catch (e) {
        showToast(e.message);
    }
};

window.refreshAdminDashboard = async function() {
    if (window.updateNotifBadge) {
        await window.updateNotifBadge();
    }
    if (state.lastRenderedView === 'admin') {
        const container = document.querySelector('#app-root .container');
        if (container) {
            const currentView = state.lastRenderedView;
            state.lastRenderedView = null; 
            await renderView(currentView);
        }
    }
};

window.adminGenerateUsdtWallet = async function(memberId) {
    return window.approveUsdtWalletRequest(memberId);
};

window.adminProcessUsdtWithdrawal = async function(txId, action) {
    const isKo = state.currentLang === 'ko';
    const actionText = action === 'approve' ? (isKo ? '승인' : 'Approve') : (isKo ? '거절' : 'Reject');
    const actionColor = action === 'approve' ? 'var(--accent-green)' : 'var(--accent-red)';
    
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:400px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative;">
                <h2 style="color:${actionColor}; margin-bottom:15px; font-size:1.4rem;">🪙 ${isKo ? `USDT 출금 ${actionText}` : `USDT Withdrawal ${actionText}`}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:20px; line-height:1.5;">
                    ${isKo ? `이 USDT 온체인 출금 요청을 ${actionText}하시겠습니까?` : `Are you sure you want to ${action.toLowerCase()} this USDT on-chain withdrawal request?`}
                </p>
                <div style="display:flex; gap:12px; justify-content:center;">
                    <button id="btn-withdraw-confirm" class="btn-primary" style="flex:1; padding:10px; background:${actionColor}; border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;">${isKo ? '확인' : 'Confirm'}</button>
                    <button class="btn-secondary" style="flex:1; padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
    
    document.getElementById('btn-withdraw-confirm').onclick = async () => {
        const _c = document.getElementById('btn-withdraw-confirm');
        _c.disabled = true; _c.style.opacity = '0.6';
        const contentDiv = m.querySelector('.modal-content');
        if (action === 'approve') {
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-gold); margin-bottom:20px; font-size:1.4rem;">⚡ ${isKo ? '출금 처리 중' : 'Processing Withdrawal...'}</h2>
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:30px 0;">
                    <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin-bottom:15px;"></div>
                    <div style="font-size:0.85rem; color:var(--text-secondary);">${isKo ? '싱가포르 보안 서버에 출금 전문을 전송하고 있습니다...' : 'Broadcasting withdrawal to Singapore Crypto Gateway...'}</div>
                </div>
            `;
        } else {
            closeModal();
        }
        
        try {
            const res = await api.adminProcessUsdtWithdrawal(txId, action);
            if (action === 'approve') {
                contentDiv.innerHTML = `
                    <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.4rem;">✅ ${isKo ? '출금 완료' : 'Withdrawal Completed'}</h2>
                    <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5;">
                        ${isKo ? '싱가포르 게이트웨이에서 USDT 출금이 성공적으로 실행되었습니다!' : 'USDT withdrawal has been executed successfully via Singapore gateway!'}
                    </p>
                    ${res.tx_hash ? `
                        <div style="padding:15px; background:rgba(34,197,94,0.08); border-radius:8px; border:1px solid rgba(34,197,94,0.2); font-size:0.85rem; color:white; margin-bottom:20px; text-align:left; font-family:monospace; word-break:break-all; line-height:1.4;">
                            <div style="font-weight:700; color:var(--accent-green); font-size:0.75rem; text-transform:uppercase; margin-bottom:6px; font-family:'Inter', sans-serif;">Transaction Hash</div>
                            ${res.tx_hash}
                        </div>
                    ` : ''}
                    <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" id="btn-withdraw-success-ok">${isKo ? '확인' : 'Got it'}</button>
                    <button class="modal-close" id="btn-withdraw-success-close">&times;</button>
                `;
                
                const handleSuccessClose = async () => {
                    closeModal();
                    if (window.refreshAdminDashboard) {
                        await window.refreshAdminDashboard();
                    }
                    if (window.currentAdminListType === 'payout_requests') {
                        showAdminList('payout_requests').then(() => {
                            setTimeout(() => switchPayoutTab('usdt'), 100);
                        });
                    } else if (document.getElementById('usdt-withdrawals-content')) {
                        showAdminUsdtWithdrawals();
                    }
                };
                document.getElementById('btn-withdraw-success-ok').onclick = handleSuccessClose;
                document.getElementById('btn-withdraw-success-close').onclick = handleSuccessClose;
            } else {
                showToast(isKo ? '출금 요청이 거절되었습니다.' : 'Withdrawal request rejected.');
                if (window.refreshAdminDashboard) {
                    await window.refreshAdminDashboard();
                }
                if (window.currentAdminListType === 'payout_requests') {
                    showAdminList('payout_requests').then(() => {
                        setTimeout(() => switchPayoutTab('usdt'), 100);
                    });
                } else if (document.getElementById('usdt-withdrawals-content')) {
                    showAdminUsdtWithdrawals();
                }
            }
        } catch (e) {
            if (action === 'approve') {
                contentDiv.innerHTML = `
                    <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.4rem;">❌ ${isKo ? '출금 실패' : 'Withdrawal Failed'}</h2>
                    <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5; text-align:left;">
                        ${isKo ? '출금 처리 중 오류가 발생했습니다:' : 'An error occurred during withdrawal processing:'}<br>
                        <span style="color:var(--accent-red); font-weight:bold; font-family:monospace; font-size:0.8rem; word-break:break-all; display:block; margin-top:8px; padding:10px; background:rgba(239,68,68,0.08); border-radius:6px; border:1px solid rgba(239,68,68,0.2);">${e.message}</span>
                    </p>
                    <p style="font-size:0.8rem; color:var(--text-secondary); margin-bottom:20px; line-height:1.4; text-align:left;">
                        ${isKo ? '💡 <strong>해결 방법:</strong> 이 지갑은 현재 수수료를 지불하기 위한 TRX 코인이 부족합니다. 관리자가 개인 또는 회사 지갑에서 이 지갑 주소로 약 45 TRX를 전송하여 활성화한 후 재시도하시거나, 아래 버튼을 클릭하여 수동 출금 완료(오프체인)로 기록할 수 있습니다.' : '💡 <strong>Solution:</strong> The sending wallet lacks TRX to pay network fees. You can fuel it by sending ~45 TRX from your wallet, or click below to mark this withdrawal as manually approved (off-chain bypass).'}
                    </p>
                    <div style="display:flex; flex-direction:column; gap:10px;">
                        <button class="btn-primary" style="padding:10px; background:var(--accent-gold); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;" id="btn-withdraw-override">${isKo ? '수동 승인 처리 (게이트웨이 우회)' : 'Approve with Manual Override'}</button>
                        <button class="btn-secondary" style="padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '닫기' : 'Cancel'}</button>
                    </div>
                `;
                
                const handleSuccessClose = async () => {
                    closeModal();
                    if (window.refreshAdminDashboard) {
                        await window.refreshAdminDashboard();
                    }
                    if (window.currentAdminListType === 'payout_requests') {
                        showAdminList('payout_requests').then(() => {
                            setTimeout(() => switchPayoutTab('usdt'), 100);
                        });
                    } else if (document.getElementById('usdt-withdrawals-content')) {
                        showAdminUsdtWithdrawals();
                    }
                };

                document.getElementById('btn-withdraw-override').onclick = async () => {
                    contentDiv.innerHTML = `
                        <h2 style="color:var(--accent-gold); margin-bottom:20px; font-size:1.4rem;">⚡ ${isKo ? '수동 승인 처리 중' : 'Processing Manual Override...'}</h2>
                        <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:30px 0;">
                            <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin-bottom:15px;"></div>
                        </div>
                    `;
                    try {
                        const res = await apiCall(`/api/admin/usdt-withdrawals/${txId}/process`, 'POST', { action: 'approve', manual_override: true });
                        contentDiv.innerHTML = `
                            <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.4rem;">✅ ${isKo ? '수동 승인 완료' : 'Manual Approval Completed'}</h2>
                            <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5;">
                                ${isKo ? '게이트웨이를 거치지 않고 오프체인 수동 출금 완료로 기록되었습니다.' : 'Recorded as off-chain manual withdrawal successfully!'}
                            </p>
                            <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" id="btn-withdraw-override-ok">${isKo ? '확인' : 'Got it'}</button>
                        `;
                        document.getElementById('btn-withdraw-override-ok').onclick = handleSuccessClose;
                    } catch (err) {
                        showToast(err.message);
                        closeModal();
                    }
                };
            } else {
                showToast('Error: ' + e.message);
            }
        }
    };
};

window.toggleFreezeMember = async function(userId, freeze) {
    const isKo = state.currentLang === 'ko';
    const user = window.adminUsersMap ? window.adminUsersMap[userId] : null;
    const name = user ? `${user.full_name || 'Member'} (${user.email})` : 'this member';
    if (!confirm(isKo
        ? (freeze ? `정말 ${name}님의 계정을 동결하시겠습니까?` : `정말 ${name}님의 계정 동결을 해제하시겠습니까?`)
        : (freeze ? `Are you sure you want to freeze ${name}'s account?` : `Are you sure you want to unfreeze ${name}'s account?`))) return;
    try {
        if (freeze) {
            await api.freezeMember(userId);
            showToast(isKo ? '계정이 동결되었습니다.' : 'Account frozen');
        } else {
            await api.unfreezeMember(userId);
            showToast(isKo ? '계정 동결이 해제되었습니다.' : 'Account unfrozen');
        }
        closeModal();
        showAdminList(window.currentAdminListType || 'users');
    } catch (err) { showToast(err.message); }
};

window.impersonateUser = async function (userId) {
    const isKo = state.currentLang === 'ko';
    const user = window.adminUsersMap ? window.adminUsersMap[userId] : null;
    const name = user ? `${user.full_name || 'Member'} (${user.email})` : 'this member';
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:440px; text-align:center;">
                <h2 style="color:var(--accent-gold); font-size:1.25rem;">🔐 ${isKo ? '회원 계정 전환' : 'Member Impersonation'}</h2>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.6; margin:14px 0; text-align:left;">
                    ${isKo
                        ? `<strong>${name}</strong>님의 계정으로 전환합니다.<br><br>· <strong>지금 전환</strong>: 이 브라우저에서 즉시 해당 회원 화면으로 이동합니다.<br>· <strong>로그인 링크 복사</strong>: 다른 브라우저(새 탭/기기)에서 열면 그 회원으로 로그인된 링크가 복사됩니다.<br><br>관리자로 돌아가시려면 다시 로그인하세요.`
                        : `Switch into <strong>${name}</strong>.<br><br>· <strong>Enter as member</strong>: immediately moves this browser into that member's account.<br>· <strong>Copy login link</strong>: copies a link that logs into that member's account when opened in another browser/tab.<br><br>Log back in to return as admin.`}
                </p>
                <div style="display:flex; flex-direction:column; gap:10px; margin-top:6px;">
                    <button class="btn-primary" style="width:100%; padding:11px;" onclick="impersonateSwitchNow('${userId}')">👤 ${isKo ? '지금 전환' : 'Enter as this member'}</button>
                    <button class="btn-secondary" style="width:100%; padding:11px; border:1px solid var(--accent-gold); background:rgba(212,175,55,0.06); color:var(--accent-gold); font-weight:700;" onclick="impersonateCopyLink('${userId}', this)">🔗 ${isKo ? '로그인 링크 복사' : 'Copy login link'}</button>
                    <button class="btn-outline" style="width:100%; padding:8px;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.impersonateSwitchNow = async function (userId) {
    const isKo = state.currentLang === 'ko';
    try {
        const res = await apiCall('/api/admin/users/' + userId + '/impersonate', 'POST', {});
        state.token = res.access_token;
        localStorage.setItem('telox_token', res.access_token);
        await window.fetchCurrentUser();
        closeModal();
        state.lastRenderedView = null;
        navigateTo('dashboard');
        UI.requestUpdate();
        showToast(isKo
            ? `✅ ${(res.member && res.member.full_name) || '회원'} 계정으로 전환되었습니다 (관리자 복귀: 다시 로그인)`
            : `✅ Now operating as ${(res.member && res.member.full_name + ' (' + res.member.email + ')') || 'member'} (re-login to return)`, 'success');
    } catch (e) {
        showToast(e.message || (isKo ? '전환 실패' : 'Impersonation failed'), 'error');
    }
};

window.impersonateCopyLink = async function (userId, btn) {
    const isKo = state.currentLang === 'ko';
    if (btn) { btn.disabled = true; btn.innerHTML = isKo ? '⏳ 생성 중...' : '⏳ Creating...'; }
    try {
        const res = await apiCall('/api/admin/users/' + userId + '/impersonate', 'POST', {});
        if (!res.access_token) throw new Error(isKo ? '토큰을 받지 못했습니다.' : 'No token returned.');
        const link = (window.location.origin || (window.location.protocol + '//' + window.location.host)) + '/?impersonate=' + encodeURIComponent(res.access_token);
        try {
            await navigator.clipboard.writeText(link);
            closeModal();
            showToast(isKo ? '✅ 로그인 링크가 복사되었습니다. 다른 브라우저에서 열어보세요.' : '✅ Login link copied. Open it in another browser.', 'success');
        } catch (e) {
            showImpersonateLinkModal(link);
        }
    } catch (e) {
        showToast(e.message || (isKo ? '링크 생성 실패' : 'Failed to create link'), 'error');
    } finally {
        if (btn) { btn.disabled = false; btn.innerHTML = isKo ? '🔗 로그인 링크 복사' : '🔗 Copy login link'; }
    }
};

window.showImpersonateLinkModal = function (link) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:460px; text-align:center;">
                <h2 style="color:var(--accent-gold); font-size:1.2rem;">🔗 ${isKo ? '로그인 링크' : 'Login Link'}</h2>
                <p style="font-size:0.8rem; color:var(--text-secondary); margin:12px 0;">${isKo ? '아래 링크를 복사해 다른 브라우저에서 열면 해당 회원으로 로그인됩니다.' : 'Copy the link below and open it in another browser to log in as that member.'}</p>
                <div style="padding:10px; background:var(--bg-tertiary); border:1px solid var(--border-light); border-radius:8px; font-family:monospace; font-size:0.68rem; color:var(--accent-gold); word-break:break-all; text-align:left; max-height:140px; overflow-y:auto; margin-bottom:12px;">${link}</div>
                <div style="display:flex; gap:10px;">
                    <button class="btn-primary" style="flex:1; padding:10px;" onclick="copyText(\`${link}\`); closeModal(); showToast('${isKo ? '✅ 링크가 복사되었습니다.' : '✅ Link copied.'}', 'success');">📋 ${isKo ? '복사' : 'Copy'}</button>
                    <button class="btn-outline" style="flex:1; padding:8px;" onclick="closeModal()">${isKo ? '닫기' : 'Close'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>`;
    m.classList.remove('hidden');
};

window.addAdminSupplier = async function() {
    const isKo = state.currentLang === 'ko';
    const company = document.getElementById('sup-company').value.trim();
    const pct = parseFloat(document.getElementById('sup-pct').value) || 25;
    const product_ids = Array.from(document.querySelectorAll('.sup-prod-check:checked')).map(c => parseInt(c.value));
    if (!company) { showToast(isKo ? '회사명을 입력하세요' : 'Company name is required'); return; }
    try {
        await apiCall('/api/admin/suppliers', 'POST', {company_name: company, allocation_pct: pct, product_ids});
        showToast(isKo ? '공급사 생성됨' : 'Supplier created');
        showAdminList('suppliers');
    } catch (err) { showToast(err.message || String(err)); }
};

window.toggleAdminSupplier = async function(id, makeActive) {
    const isKo = state.currentLang === 'ko';
    try {
        await apiCall('/api/admin/suppliers/' + id, 'PATCH', {is_active: !!makeActive});
        showToast(isKo ? '공급사 상태 변경됨' : 'Supplier status updated');
        showAdminList('suppliers');
    } catch (err) { showToast(err.message || String(err)); }
};

window.genSupplierCode = async function(id) {
    const isKo = state.currentLang === 'ko';
    try {
        const r = await apiCall('/api/admin/suppliers/' + id + '/code', 'POST');
        const fullLink = window.location.origin + (r.secure_link || '');
        const sub = document.createElement('div');
        sub.id = 'supplier-code-modal';
        sub.innerHTML = `
            <div class="modal-backdrop" style="z-index:10000;">
                <div class="modal-content" style="max-width:460px; padding:24px; position:relative; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px; box-shadow:0 10px 30px rgba(0,0,0,0.5);">
                    <button class="modal-close" style="position:absolute; top:10px; right:14px; font-size:1.3rem; color:var(--text-secondary); background:none; border:none; cursor:pointer;" onclick="document.getElementById('supplier-code-modal').remove()">&times;</button>
                    <h3 style="color:var(--accent-gold); margin-bottom:6px; font-size:1.05rem;">${isKo ? '임시 인증 코드 발급됨' : 'Temporary Auth Code Generated'}</h3>
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:14px;">${isKo ? '아래 정보를 해당 공급사에게 보내세요. 코드는 15분간 유효합니다.' : 'Send this to the supplier. The code expires in 15 minutes.'}</div>
                    <div style="padding:16px; background:var(--bg-primary); border:1px solid var(--border-light); border-radius:8px; margin-bottom:14px;">
                        <div style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px; margin-bottom:4px;">${isKo ? '인증 코드' : 'Auth Code'}</div>
                        <div style="font-size:1.6rem; font-weight:800; letter-spacing:6px; color:var(--accent-green); font-family:monospace;">${r.temp_code}</div>
                    </div>
                    <div style="padding:14px; background:var(--bg-primary); border:1px solid var(--border-light); border-radius:8px; margin-bottom:16px; word-break:break-all;">
                        <div style="font-size:0.65rem; color:var(--text-secondary); text-transform:uppercase; letter-spacing:0.5px; margin-bottom:4px;">${isKo ? '보안 링크' : 'Secure Link'}</div>
                        <div style="font-size:0.75rem; color:var(--text-primary); font-family:monospace;">${fullLink}</div>
                    </div>
                    <div style="display:flex; gap:10px;">
                        <button class="btn-primary" style="flex:1; padding:10px; background:var(--accent-gold); border:none; color:#000; font-weight:700; border-radius:6px; cursor:pointer;" onclick="copyText('${r.temp_code}')">${isKo ? '코드 복사' : 'Copy Code'}</button>
                        <button class="btn-primary" style="flex:1; padding:10px; background:var(--accent-blue); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;" onclick="copyText('${fullLink.replace(/'/g, "\\'")}')">${isKo ? '링크 복사' : 'Copy Link'}</button>
                    </div>
                </div>
            </div>`;
        document.body.appendChild(sub);
        showToast(isKo ? '인증 코드가 생성되었습니다' : 'Auth code generated');
    } catch (err) { showToast(err.message || String(err)); }
};

window.copySupplierLink = function(id, link) {
    const isKo = state.currentLang === 'ko';
    const full = window.location.origin + link;
    navigator.clipboard.writeText(full).then(() => showToast(isKo ? '링크가 복사되었습니다' : 'Secure link copied')).catch(() => showToast(full));
};

window.editAdminSupplier = async function(id) {
    const isKo = state.currentLang === 'ko';
    try {
        const data = await apiCall('/api/admin/suppliers');
        const s = (data.suppliers || []).find(x => x.id === id);
        const prods = data.products || [];
        if (!s) return showToast('Supplier not found');
        const checks = prods.map(p => `
            <label style="display:flex; align-items:center; gap:6px; font-size:0.75rem; color:var(--text-primary); cursor:pointer; margin-right:14px;">
                <input type="checkbox" class="edit-prod-check" value="${p.id}" ${(s.product_ids || []).includes(p.id) ? 'checked' : ''} style="accent-color:var(--accent-gold);"> ${p.name_en || ('Product ' + p.id)}
            </label>`).join('');
        const sub = document.createElement('div');
        sub.id = 'supplier-edit-modal';
        sub.innerHTML = `
            <div class="modal-backdrop" style="z-index:10000;">
                <div class="modal-content" style="max-width:480px; padding:24px; position:relative; background:var(--bg-secondary); border:1px solid var(--border-light); border-radius:12px; box-shadow:0 10px 30px rgba(0,0,0,0.5);">
                    <button class="modal-close" style="position:absolute; top:10px; right:14px; font-size:1.3rem; color:var(--text-secondary); background:none; border:none; cursor:pointer;" onclick="document.getElementById('supplier-edit-modal').remove()">&times;</button>
                    <h3 style="color:var(--accent-gold); margin-bottom:14px; font-size:1.05rem;">${isKo ? '공급사 편집' : 'Edit Supplier'}</h3>
                    <label style="display:block; font-size:0.75rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '회사명' : 'Company Name'}</label>
                    <input type="text" id="edit-sup-company" value="${(s.company_name || '').replace(/"/g, '&quot;')}" style="width:100%; padding:9px 10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-primary); color:white; font-size:0.8rem; outline:none; margin-bottom:12px;">
                    <label style="display:block; font-size:0.75rem; color:var(--text-secondary); margin-bottom:4px;">${isKo ? '배분율 (%)' : 'Allocation %'}</label>
                    <input type="number" id="edit-sup-pct" value="${s.allocation_pct}" style="width:100px; padding:9px 10px; border-radius:6px; border:1px solid var(--border-light); background:var(--bg-primary); color:white; font-size:0.8rem; outline:none; margin-bottom:12px;">
                    <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:6px;">${isKo ? '제품' : 'Products'}</div>
                    <div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px;">${checks}</div>
                    <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-gold); border:none; color:#000; font-weight:700; border-radius:6px; cursor:pointer;" onclick="saveAdminSupplier('${id}')">${isKo ? '저장' : 'Save'}</button>
                </div>
            </div>`;
        document.body.appendChild(sub);
    } catch (err) { showToast(err.message || String(err)); }
};

window.saveAdminSupplier = async function(id) {
    const isKo = state.currentLang === 'ko';
    const company = document.getElementById('edit-sup-company').value.trim();
    const pct = parseFloat(document.getElementById('edit-sup-pct').value) || 25;
    const product_ids = Array.from(document.querySelectorAll('.edit-prod-check:checked')).map(c => parseInt(c.value));
    try {
        await apiCall('/api/admin/suppliers/' + id, 'PATCH', {company_name: company, allocation_pct: pct, product_ids});
        document.getElementById('supplier-edit-modal').remove();
        showToast(isKo ? '저장됨' : 'Saved');
        showAdminList('suppliers');
    } catch (err) { showToast(err.message || String(err)); }
};

window.approveUsdtWalletRequest = async function(userId) {
    const isKo = state.currentLang === 'ko';
    const user = window.adminUsersMap ? window.adminUsersMap[userId] : null;
    const userDisplay = user ? `${user.full_name || 'Member'} (${user.email})` : 'this member';
    
    const m = document.getElementById('modal-container');
    const depositInfo = (window._issuanceDepositMap && window._issuanceDepositMap[userId]) || null;
    const depositReceived = !depositInfo || depositInfo.status === 'DEPOSIT_RECEIVED';
    const issNetwork = (depositInfo && depositInfo.network) || 'TRC-20';
    const issBep20 = issNetwork === 'BEP-20';
    const issExplorerBase = issBep20 ? 'https://bscscan.com/tx/' : 'https://tronscan.org/#/transaction/';
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:500px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative;">
                <h2 style="color:var(--accent-gold); margin-bottom:15px; font-size:1.4rem;">🔒 ${isKo ? '지갑 발급 승인' : 'Issue USDT Wallet'}</h2>
                <div style="margin-bottom:10px; display:flex; justify-content:center;">
                    <span style="font-size:0.7rem; font-weight:700; padding:3px 10px; border-radius:10px; background:${issBep20 ? 'rgba(240,185,11,0.15)' : 'rgba(199,139,74,0.15)'}; color:${issBep20 ? '#F0B90B' : '#c78b4a'}; border:1px solid ${issBep20 ? 'rgba(240,185,11,0.4)' : 'rgba(199,139,74,0.4)'};">${issNetwork}</span>
                </div>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5;">
                    ${isKo ? `이 회원에게 새로운 USDT ${issNetwork} 지갑을 자동으로 발급하시겠습니까?` : `Are you sure you want to issue a new USDT ${issNetwork} wallet for this member?`}
                </p>
                <div style="padding:12px; background:rgba(255,255,255,0.03); border-radius:8px; border:1px solid rgba(255,255,255,0.06); font-size:0.85rem; color:var(--text-secondary); margin-bottom:20px; text-align:left; line-height:1.4;">
                    <strong>${isKo ? '대상 회원' : 'Member'}:</strong> ${userDisplay}<br>
                    <strong>${isKo ? '발급 API 서버' : 'Issuing Server'}:</strong> Singapore Crypto Core Gateway
                    ${depositInfo ? `
                    <br><strong>${isKo ? '외부 입금 (부족분)' : 'External Payment (shortfall)'}:</strong> <span style="color:${depositReceived ? 'var(--accent-green)' : 'var(--accent-gold)'}">${depositReceived ? '✅ Received (verified on-chain)' : '⏳ Not yet received'}</span>
                    ${depositInfo.external_from ? `<br><strong>${isKo ? '보낸 주소' : 'From'}:</strong> <span style="font-family:monospace;">${depositInfo.external_from}</span>` : ''}
                    ${depositInfo.deposit_tx_hash ? `<br><strong>TX:</strong> <span style="font-family:monospace;">${depositInfo.deposit_tx_hash}</span> <a href="${issExplorerBase}${depositInfo.deposit_tx_hash}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-blue); font-weight:600; text-decoration:none;">🔍 ${issBep20 ? 'BscScan 확인' : 'TronScan 확인'}</a>` : ''}` : ''}
                    <br><strong>${isKo ? '발급 시' : 'On issuance'}:</strong> $50 ${isKo ? '→ 회원 USDT 지갑 충전금 + $50 온체인 가스(가스는 무료 충전, 발급 비용에 포함) + $10 수수료 (총 $110, 현금 우선 — 부족분만 외부 USDT 입금)' : '→ $50 USDT credit to wallet + $50 on-chain gas funded (covered by issuance cost) + $10 fee (Total $110, cash-first; only shortfall sent externally)'}
                    ${issBep20 ? `<br><strong>${isKo ? 'BNB 가스 설정 ($50)' : 'BNB Gas Setup ($50)'}:</strong> ${isKo ? '발급 비용에 포함된 $50 상당 BNB를 새 지갑에 무료 충전 (별도 현금 차감 없음)' : '$50 of BNB funded free into the new wallet — covered by the issuance cost, no extra cash deduction'}` : ''}
                </div>
                ${!depositReceived ? `
                <div style="padding:12px; background:rgba(255,183,77,0.08); border-radius:8px; border:1px solid rgba(255,183,77,0.3); font-size:0.8rem; color:var(--accent-gold); margin-bottom:20px; text-align:left; line-height:1.5;">
                    ⚠️ ${isKo ? '아직 부족분 입금이 확인되지 않았습니다. 발급을 진행하려면 먼저 회원이 회사 지갑으로 부족분 USDT를 보내야 하며, 온체인에서 입금이 확인되어야 합니다.' : 'The shortfall deposit has not been received yet. The member must first send the shortfall USDT to the corporate wallet, and the deposit must be verified on-chain before issuing.'}
                </div>` : ''}
                <div style="display:flex; gap:12px; justify-content:center;">
                    <button id="btn-generate-confirm" class="btn-primary" style="flex:1; padding:10px; background:var(--accent-green); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer; ${!depositReceived ? 'opacity:0.5;' : ''}" ${!depositReceived ? 'disabled' : ''}>${isKo ? '승인 및 지갑 생성' : 'Approve & Issue'}</button>
                    <button class="btn-secondary" style="flex:1; padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
    
    document.getElementById('btn-generate-confirm').onclick = async () => {
        const contentDiv = m.querySelector('.modal-content');
        contentDiv.innerHTML = `
            <h2 style="color:var(--accent-gold); margin-bottom:20px; font-size:1.4rem;">⚡ ${isKo ? '지갑 발급 중' : 'Issuing Wallet...'}</h2>
            <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:30px 0;">
                <div style="width:40px; height:40px; border:4px solid rgba(255,255,255,0.1); border-top-color:var(--accent-gold); border-radius:50%; animation: spin 1s linear infinite; margin-bottom:15px;"></div>
                <div style="font-size:0.85rem; color:var(--text-secondary);">${isKo ? '싱가포르 보안 서버에 지갑 생성을 요청하고 있습니다...' : 'Requesting wallet generation from Singapore core server...'}</div>
            </div>
        `;
        
        try {
            const result = await api.adminGenerateUsdtWallet(userId);
            const address = result.address;
            const issuedNetwork = result.network || issNetwork;
            
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-green); margin-bottom:15px; font-size:1.4rem;">✅ ${isKo ? '지갑 발급 완료' : 'Wallet Issued Successfully'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5;">
                    ${isKo ? `싱가포르 서버에서 새로운 ${issuedNetwork} 지갑 주소가 성공적으로 발급되었습니다!` : `A new ${issuedNetwork} wallet address has been generated successfully from the Singapore server!`}
                </p>
                ${result.gas_setup ? (result.gas_setup.success ? `
                <div style="padding:12px; background:rgba(240,185,11,0.08); border-radius:8px; border:1px solid rgba(240,185,11,0.25); font-size:0.8rem; color:var(--text-secondary); margin-bottom:20px; text-align:left; line-height:1.5;">
                    ⚡ ${isKo ? '온체인 가스 설정 완료' : 'On-chain Gas Setup Complete'}: ${(result.gas_setup.network || issuedNetwork)} ${isKo ? '가스 지갑에 무료 충전됨' : 'funded free into the new wallet'} (${(result.gas_setup.tx_hash || result.gas_setup.message || '')}).
                </div>` : `
                <div style="padding:12px; background:rgba(239,68,68,0.08); border-radius:8px; border:1px solid rgba(239,68,68,0.25); font-size:0.8rem; color:var(--accent-red); margin-bottom:20px; text-align:left; line-height:1.5;">
                    ⚠️ ${isKo ? '온체인 가스 설정 실패' : 'On-chain Gas Setup Failed'}: ${(result.gas_setup.error || '')}
                </div>`) : ''}
                <div style="padding:15px; background:rgba(34,197,94,0.08); border-radius:8px; border:1px solid rgba(34,197,94,0.2); font-size:0.85rem; color:white; margin-bottom:20px; text-align:left; font-family:monospace; word-break:break-all; line-height:1.4; display:flex; align-items:center; gap:10px;">
                    <div style="flex:1;">
                        <div style="font-weight:700; color:var(--accent-green); font-size:0.75rem; text-transform:uppercase; margin-bottom:6px; font-family:'Inter', sans-serif;">Generated USDT Address</div>
                        ${address}
                    </div>
                    <button class="icon-btn" style="padding:6px 10px; font-size:0.75rem; display:flex; align-items:center; gap:4px; background:var(--bg-tertiary); border:1px solid var(--border-light); border-radius:6px; cursor:pointer; color:white; white-space:nowrap;" onclick="copyText('${address}')">
                        📋 <span>${isKo ? '복사' : 'Copy'}</span>
                    </button>
                </div>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-blue); border:none; color:white; border-radius:6px; cursor:pointer;" id="btn-success-ok">${isKo ? '확인' : 'Got it'}</button>
                <button class="modal-close" id="btn-success-close">&times;</button>
            `;
            
            const handleSuccessClose = async () => {
                closeModal();
                if (window.refreshAdminDashboard) {
                    await window.refreshAdminDashboard();
                }
                if (window.currentAdminListType === 'users') {
                    showAdminList('users').then(() => {
                        setTimeout(() => filterWalletRequestsOnly(), 100);
                    });
                }
            };
            document.getElementById('btn-success-ok').onclick = handleSuccessClose;
            document.getElementById('btn-success-close').onclick = handleSuccessClose;
            showToast(isKo ? "지갑 생성 성공!" : "Wallet generation successful!");
        } catch (e) {
            contentDiv.innerHTML = `
                <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.4rem;">❌ ${isKo ? '지갑 발급 실패' : 'Wallet Issuance Failed'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.4;">
                    ${e.message || e}
                </p>
                <button class="btn-primary" style="width:100%; padding:10px; background:var(--accent-red); border:none; color:white; border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '닫기' : 'Close'}</button>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            `;
            showToast(isKo ? "오류가 발생했습니다." : "An error occurred.");
        }
    };
};

window.switchPayoutTab = function(tab) { /* tabs removed — single integrated payout list */ };

window.rejectUsdtWalletRequest = async function(userId) {
    const isKo = state.currentLang === 'ko';
    const user = window.adminUsersMap ? window.adminUsersMap[userId] : null;
    const userDisplay = user ? `${user.full_name || 'Member'} (${user.email})` : 'this member';
    
    const m = document.getElementById('modal-container');
    m.innerHTML = `
        <div class="modal-backdrop" onclick="if(event.target === this) closeModal()">
            <div class="modal-content" style="max-width:450px; padding:20px; border-radius:12px; background:var(--bg-secondary); border:1px solid var(--border-light); text-align:center; position:relative;">
                <h2 style="color:var(--accent-red); margin-bottom:15px; font-size:1.4rem;">❌ ${isKo ? '지갑 발급 거절' : 'Reject Wallet Request'}</h2>
                <p style="font-size:0.9rem; color:var(--text-primary); margin-bottom:15px; line-height:1.5; text-align:left;">
                    ${isKo ? `대상 회원: <strong>${userDisplay}</strong><br>지갑 발급 요청을 거절하는 사유를 입력해주세요.` : `Member: <strong>${userDisplay}</strong><br>Please enter the reason for rejecting this wallet request.`}
                </p>
                <div style="margin:15px 0; text-align:left;">
                    <textarea id="wallet-reject-reason" placeholder="${isKo ? '거절 사유를 입력하세요...' : 'Enter rejection reason...'}" style="width:100%; height:80px; padding:10px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white; font-family:inherit; font-size:0.85rem; box-sizing:border-box;"></textarea>
                </div>
                <div style="display:flex; gap:12px; justify-content:center; margin-top:20px;">
                    <button id="btn-reject-wallet-confirm" class="btn-primary" style="flex:1; padding:10px; background:var(--accent-red); border:none; color:white; font-weight:700; border-radius:6px; cursor:pointer;">${isKo ? '거절 확인' : 'Confirm Reject'}</button>
                    <button class="btn-secondary" style="flex:1; padding:10px; background:var(--bg-tertiary); color:white; border:1px solid var(--border-light); border-radius:6px; cursor:pointer;" onclick="closeModal()">${isKo ? '취소' : 'Cancel'}</button>
                </div>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
        </div>
    `;
    m.classList.remove('hidden');
    
    document.getElementById('btn-reject-wallet-confirm').onclick = async () => {
        const reason = document.getElementById('wallet-reject-reason').value.trim();
        if (!reason) {
            showToast(isKo ? '거절 사유를 입력해주세요.' : 'Please enter a reason.');
            return;
        }
        
        closeModal();
        try {
            await api.adminRejectWalletRequest(userId, reason);
            showToast(isKo ? '요청이 거절되었습니다.' : 'Wallet request rejected.');
            if (window.refreshAdminDashboard) {
                await window.refreshAdminDashboard();
            }
            if (window.currentAdminListType === 'users') {
                showAdminList('users').then(() => {
                    setTimeout(() => filterWalletRequestsOnly(), 100);
                });
            }
        } catch (e) {
            showToast(e.message);
        }
    };
};

window.reviewEmailRequest = function(requestId, status) {
    const isKo = state.currentLang === 'ko';
    const actionText = status === 'APPROVED' ? (isKo ? '승인' : 'Approve') : (isKo ? '거절' : 'Reject');
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width: 400px; padding: 20px;">
        <h2>${isKo ? `이메일 요청 ${actionText}` : `${actionText} Email Request`}</h2>
        <form id="review-email-form" style="margin-top: 15px;">
            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:5px;">
                ${isKo ? '관리자 메모 (선택사항)' : 'Admin Notes (Optional)'}
            </label>
            <input type="text" id="review-email-notes" style="width:100%; padding:10px; margin-bottom:15px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            <button type="submit" class="btn-primary" style="width:100%; padding:12px; background:${status === 'APPROVED' ? 'var(--accent-green)' : 'var(--accent-red)'}">
                ${actionText}
            </button>
        </form>
        <button class="modal-close" onclick="showAdminList('email_requests')">&times;</button>
    </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('review-email-form').onsubmit = async (e) => {
        e.preventDefault();
        const submitBtn = document.getElementById('review-email-form').querySelector('button[type="submit"]');
        if (submitBtn.disabled) return;
        submitBtn.disabled = true;
        const notes = document.getElementById('review-email-notes').value.trim();
        try {
            await api.adminReviewEmailRequest(requestId, status, notes);
            showToast(isKo ? '처리가 완료되었습니다.' : 'Request updated successfully!', 'success');
            closeModal();
            showAdminList('email_requests');
            if (window.refreshAdminDashboard) {
                await window.refreshAdminDashboard();
            }
        } catch (err) {
            submitBtn.disabled = false;
            showToast(err.message, 'error');
            showAdminList('email_requests');
        }
    };
};

window.changeEmailQuota = function(accountId, currentQuota) {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width: 400px; padding: 20px;">
        <h2>${isKo ? '이메일 용량 변경' : 'Update Email Quota'}</h2>
        <form id="quota-email-form" style="margin-top: 15px;">
            <label style="font-size:0.8rem; color:var(--text-secondary); display:block; margin-bottom:5px;">
                ${isKo ? '용량 설정 (MB 단위)' : 'Quota (in MB)'}
            </label>
            <input type="number" id="quota-email-val" value="${currentQuota}" min="10" max="10240" required style="width:100%; padding:10px; margin-bottom:15px; border-radius:8px; border:1px solid var(--border-light); background:var(--bg-tertiary); color:white;">
            <button type="submit" class="btn-primary" style="width:100%; padding:12px;">
                ${isKo ? '변경 사항 저장' : 'Save Changes'}
            </button>
        </form>
        <button class="modal-close" onclick="showAdminList('email_requests')">&times;</button>
    </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('quota-email-form').onsubmit = async (e) => {
        e.preventDefault();
        const quota = parseInt(document.getElementById('quota-email-val').value);
        try {
            await api.adminUpdateEmailAccount(accountId, { quota_mb: quota });
            showToast(isKo ? '용량이 성공적으로 업데이트되었습니다.' : 'Quota updated successfully!', 'success');
            closeModal();
            showAdminList('email_requests');
        } catch (err) {
            showToast(err.message, 'error');
        }
    };
};

window.changeEmailAccountStatus = function(accountId, newStatus) {
    const isKo = state.currentLang === 'ko';
    const statusLabels = {
        'ACTIVE': isKo ? '활성화' : 'Activate',
        'SUSPENDED': isKo ? '일시 중지' : 'Suspend',
        'REVOKED': isKo ? '영구 회수' : 'Revoke'
    };
    const actionText = statusLabels[newStatus];
    const m = document.getElementById('modal-container');
    m.innerHTML = `<div class="modal-backdrop"><div class="modal-content" style="max-width: 400px; padding: 20px;">
        <h2>${isKo ? `계정 상태 변경: ${actionText}` : `Change Status: ${actionText}`}</h2>
        <p style="font-size:0.85rem; color:var(--text-secondary); margin-bottom:20px; line-height:1.5;">
            ${isKo ? `이메일 계정 상태를 <b>${actionText}</b> 상태로 변경하시겠습니까?` : `Are you sure you want to change the email account status to <b>${newStatus}</b>?`}
        </p>
        <div style="display:flex; gap:10px;">
            <button class="btn-secondary" style="flex:1;" onclick="showAdminList('email_requests')">${isKo ? '취소' : 'Cancel'}</button>
            <button id="confirm-status-btn" class="btn-primary" style="flex:1; background:${newStatus === 'ACTIVE' ? 'var(--accent-green)' : (newStatus === 'SUSPENDED' ? 'var(--accent-gold)' : 'var(--accent-red)')}">${actionText}</button>
        </div>
        <button class="modal-close" onclick="showAdminList('email_requests')">&times;</button>
    </div></div>`;
    m.classList.remove('hidden');
    document.getElementById('confirm-status-btn').onclick = async (e) => {
            try {
                await api.adminUpdateEmailAccount(accountId, { status: newStatus });
                showToast(isKo ? '상태가 업데이트되었습니다.' : 'Status updated successfully!', 'success');
                closeModal();
                showAdminList('email_requests');
            } catch (err) {
                showToast(err.message, 'error');
            }
        };
    };

function cleanUsdtDesc(d) {
    if (!d) return d;
    let s = String(d)
        .replace(/\bT[1-9A-HJ-NP-Za-km-z]{33}\b/g, '')
        .replace(/\b0x[a-fA-F0-9]{40}\b/g, '')
        .replace(/\s+to\s*$/i, '')
        .replace(/\s+from\s*$/i, '')
        .replace(/\s{2,}/g, ' ')
        .trim();
    return s;
}

window.filterUsdtTx = function(f) {
    window._usdtTxFilter = f;
    renderUsdtTxRows(f);
};

window.filterUsdtTxNet = function(n) {
    window._usdtTxNetFilter = n;
    document.querySelectorAll('.usdt-tx-net-tab').forEach(b => {
        const active = b.dataset.net === n;
        b.style.background = active ? 'var(--accent-gold)' : 'var(--bg-tertiary)';
        b.style.color = active ? 'black' : 'var(--text-secondary)';
        b.style.fontWeight = active ? '800' : '600';
    });
    renderUsdtTxRows(window._usdtTxFilter || 'all');
};

window.renderUsdtTxRows = function(filter) {
    const isKo = state.currentLang === 'ko';
    const tbody = document.getElementById('usdt-tx-tbody');
    if (!tbody) return;
    document.querySelectorAll('.usdt-tx-tab').forEach(b => {
        const active = b.dataset.filter === filter;
        b.style.background = active ? 'var(--accent-gold)' : 'var(--bg-tertiary)';
        b.style.color = active ? 'black' : 'var(--text-secondary)';
        b.style.fontWeight = active ? '800' : '600';
    });
    const isExternalWalletFilter = filter === 'external_wallet';
    const isPendingFilter = filter === 'pending';
    const data = (window._usdtTxData || []).filter(t => {
        if (filter === 'all') return true;
        if (isPendingFilter) return !!t.pending;
        if (isExternalWalletFilter) {
            // External wallet: tx involves a member's registered external wallet (TRC20/BEP20) and ≥$0.49
            const amtOk = (t.amount || 0) >= 0.49;
            const hasExt = !!(t.from_address && t.from_address.length > 10) || !!(t.to_address && t.to_address.length > 10);
            const isExtType = ['deposit','external_transfer','withdrawal','payout'].includes(t.tx_type);
            return amtOk && hasExt && isExtType;
        }
        return t.tx_type === filter;
    });
    const netF = window._usdtTxNetFilter || 'net-all';
    const data2 = netF === 'net-all' ? data : data.filter(t => {
        const txNet = t.network || 'TRC-20';
        return netF === 'net-trc20' ? txNet === 'TRC-20' : txNet === 'BEP-20';
    });
    // Pending banner: deposits received but not yet matched to a member/order.
    if (isPendingFilter) {
        const bannerEl = document.getElementById('usdt-tx-pending-banner');
        if (bannerEl) {
            bannerEl.style.display = data2.length ? 'block' : 'none';
            bannerEl.innerHTML = (isKo
                ? `⏳ <b>입금 대기 ${data2.length}건</b> — 수신되었지만 아직 회원/주문에 연결되지 않은 입금입니다. 주문 관리(Order Management)에서 확인 후 완료 처리하세요.`
                : `⏳ <b>${data2.length} deposit(s) awaiting match</b> — received but not yet linked to a member/order. Verify in Order Management and mark the order COMPLETED to process.`);
        }
    }
    if (data2.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" style="padding:20px; text-align:center; color:var(--text-secondary);">${isKo ? '거래 내역이 없습니다.' : 'No transactions history found.'}</td></tr>`;
        return;
    }
    const feeByHash = {};
    (window._usdtTxData || []).forEach(t => {
        if ((t.tx_type === 'withdrawal' || t.tx_type === 'payout') && t.fee > 0 && t.tx_hash && t.tx_hash !== 'manual') {
            feeByHash[t.tx_hash] = t.fee;
        }
    });
    const linkedFeeLabel = isKo ? '연결 출금 수수료' : 'linked w/d fee';
    tbody.innerHTML = data2.map(tx => {
        const statusColor = tx.status === 'completed' ? 'var(--accent-green)' : (tx.status === 'failed' ? 'var(--accent-red)' : 'var(--accent-gold)');
        const txNet = tx.network || 'TRC-20';
        const txBep20 = txNet === 'BEP-20';
        // Real on-chain hash validation per chain — never render dead explorer links.
        // BSC: 0x + 64 hex. TRON: 64 hex (no 0x). Placeholders ('manual', '0x-...',
        // backfills without a hash) must show as plain text, not a 404 link.
        const _h = (tx.tx_hash || '').trim();
        const _isBscHash = /^0x[0-9a-fA-F]{64}$/.test(_h);
        const _isTronHash = /^[0-9a-fA-F]{64}$/.test(_h);
        const _hashUsable = txBep20 ? _isBscHash : _isTronHash;
        const extIncoming = tx.tx_type === 'external_transfer' && (tx.description || '').toLowerCase().includes('incoming');
        const corpOut = tx.tx_type === 'external_transfer' && !extIncoming;
        const linkedFee = (corpOut && tx.tx_hash && tx.tx_hash in feeByHash) ? feeByHash[tx.tx_hash] : null;
        const isIncoming = tx.tx_type === 'deposit'
            || tx.tx_type === 'wallet_issuance_fee'
            || tx.tx_type === 'internal_receive'
            || tx.tx_type === 'purchase'
            || extIncoming;
        const txLabelMap = {
            'payout':                       isKo ? '회원 지갑 지급' : 'Payout to Member',
            'withdrawal':                   isKo ? '외부 출금' : 'Withdraw to External',
            'deposit':                      isKo ? '회원 입금' : 'Member Deposit',
            'internal_payout':              isKo ? '내부 송금' : 'Internal Send',
            'internal_receive':             isKo ? '내부 수신' : 'Internal Receive',
            'purchase':                     isKo ? '구매 정산' : 'Purchase',
            'wallet_issuance_fee':          isKo ? '지갑 발급' : 'Wallet Issuance',
            'external_transfer':            extIncoming
                ? (isKo ? '회사 수신 (외부→회사)' : 'Corp Incoming (Ext→Corp)')
                : (isKo ? '회사 송금 (회사→외부)' : 'Corp Outgoing (Corp→Ext)'),
            'agent_fee_income':             isKo ? '에이전트 수수료 수입' : 'Agent Fee Income',
            'cashout_commission':           isKo ? '캐시아웃 수수료' : 'Cashout Commission',
            'center_operational_cost':      isKo ? '센터 운영비' : 'Center Operational Cost',
            'usdt_telox_fee':               isKo ? 'USDT 텔록스 수수료' : 'USDT TeloX Fee',
            'usdt_center_fee':              isKo ? 'USDT 센터 수수료' : 'USDT Center Fee',
            'commission':                   isKo ? '추천 수수료' : 'Sponsor Commission',
            'center_bonus':                 isKo ? '센터 보너스' : 'Center Bonus',
            'branch_bonus':                 isKo ? '지사 보너스' : 'Branch Bonus',
            'daily_dividend':               isKo ? '일일 배당' : 'Daily Dividend',
            'rank_bonus':                   isKo ? '직급 보너스' : 'Rank Bonus',
            'coin_airdrop':                 isKo ? '코인 에어드랍' : 'Coin Airdrop',
            'wallet_issuance':              isKo ? '지갑 발급' : 'Wallet Issuance',
            'wallet_replacement':           isKo ? '지갑 교체' : 'Wallet Replacement',
            'wallet_freeze_archived':       isKo ? '지갑 동결/보관' : 'Wallet Freeze/Archive',
            'wallet_replaced':              isKo ? '지갑 교체 완료' : 'Wallet Replaced',
            'auto_issue_usdt_wallet':       isKo ? '자동 USDT 지갑 발급' : 'Auto USDT Wallet Issuance',
            'cashout_commission':           isKo ? '캐시아웃 수수료' : 'Cashout Commission',
            'usdt_telox_fee':               isKo ? 'USDT 텔록스 수수료' : 'USDT TeloX Fee',
            'usdt_center_fee':              isKo ? 'USDT 센터 수수료' : 'USDT Center Fee',
            'center_operational_cost':      isKo ? '센터 운영비' : 'Center Operational Cost',
            'agent_fee_income':             isKo ? '에이전트 수수료 수입' : 'Agent Fee Income',
        };
        const typeLabel = txLabelMap[tx.tx_type] || tx.tx_type;
        const typeHintMap = {
            'payout':     isKo ? '회사 지갑 → 회원 등록 지갑 (TeloX 보관, 체인 내 이체)' : 'Corporate → member registered custodial wallet (in-chain, stays in custody)',
            'withdrawal': isKo ? '회원 지갑 → 외부 지갑 (보관 이탈, 외부 송금)' : 'Member wallet → external outside wallet (leaves custody)',
            'external_transfer': extIncoming
                ? (isKo ? '외부 지갑 → 회사 지갑 (입금)' : 'External wallet → Corporate wallet (incoming)')
                : (isKo ? '회사 지갑 → 외부 지갑 (송금)' : 'Corporate wallet → External wallet (outgoing)'),
            'deposit': isKo ? '회원이 회사 지갑으로 입금' : 'Member deposit to corporate wallet',
            'internal_payout': isKo ? '회사 → 회원 (내부 이체)' : 'Corporate → member (internal transfer)',
            'internal_receive': isKo ? '회원 → 회사 (내부 이체)' : 'Member → corporate (internal transfer)',
            'purchase': isKo ? '주문 구매 대금 정산' : 'Order purchase settlement',
            'agent_fee_income': isKo ? '센터장에게 지급되는 운영비 수입 (5%)' : 'Center head operational income (5%)',
            'cashout_commission': isKo ? '텔록스 수수료 10% (현금 지갑 재구매)' : 'TeloX fee 10% (cash wallet repurchase)',
            'center_operational_cost': isKo ? '센터 운영비 5% (회원 부담)' : 'Center operational cost 5% (member charged)',
            'usdt_telox_fee': isKo ? 'USDT 텔록스 수수료 3%' : 'USDT TeloX fee 3%',
            'usdt_center_fee': isKo ? 'USDT 센터 수수료 2%' : 'USDT Center fee 2%',
            'commission': isKo ? '스폰서 추천 수수료 10% (하우스 계정)' : 'Sponsor commission 10% (house account)',
            'center_bonus': isKo ? '센터 보너스 3% (하우스 계정)' : 'Center bonus 3% (house account)',
            'branch_bonus': isKo ? '지사 보너스 2% (하우스 계정)' : 'Branch bonus 2% (house account)',
            'daily_dividend': isKo ? '일일 배당 30% (전체 회원 분배)' : 'Daily dividend 30% (distributed to all)',
            'rank_bonus': isKo ? '직급 보너스 (하우스 계정)' : 'Rank bonus (house account)',
            'coin_airdrop': isKo ? '코인 에어드랍 (구매 금액별 차등)' : 'Coin airdrop (by purchase amount)',
        };
        const typeHint = typeHintMap[tx.tx_type] || '';
        const typeColor = isIncoming ? 'var(--accent-green)' : 'var(--accent-red)';
        const sign = isIncoming ? '+' : '-';
        const explorerTxUrl = (txBep20 ? 'https://bscscan.com/tx/' : 'https://tronscan.org/#/transaction/') + (_h || '');
        const netBadge = `<span style="font-size:0.58rem; font-weight:700; padding:1px 6px; border-radius:8px; margin-left:4px; background:${txBep20 ? 'rgba(240,185,11,0.15)' : 'rgba(199,139,74,0.15)'}; color:${txBep20 ? '#F0B90B' : '#c78b4a'}; border:1px solid ${txBep20 ? 'rgba(240,185,11,0.4)' : 'rgba(199,139,74,0.4)'};">${txNet}</span>`;
        const hashDisplay = _hashUsable ? `
            <div style="display:flex; align-items:center; gap:4px; font-family:monospace; font-size:0.65rem;">
                <span>${_h.slice(0, 10)}...${_h.slice(-10)}</span>
                <button class="icon-btn" style="padding:1px 4px; font-size:0.5rem;" onclick="copyText('${_h}')">📋</button>
                <a href="${explorerTxUrl}" target="_blank" rel="noopener noreferrer" style="font-size:0.58rem; color:var(--accent-blue); text-decoration:none; font-weight:600; white-space:nowrap;">🔍 ${txBep20 ? 'BscScan' : 'TronScan'}</a>
            </div>
        ` : (tx.tx_hash ? `
            <div style="font-family:monospace; font-size:0.62rem; color:var(--text-secondary);" title="${tx.tx_hash}">${(tx.tx_hash || '').slice(0, 14)}… <span style="font-size:0.55rem; padding:1px 5px; border-radius:8px; background:rgba(255,193,7,0.12); color:#b45309; border:1px solid rgba(255,193,7,0.3);">${isKo ? '오프체인 기록' : 'off-chain record'}</span></div>
        ` : '-');
        const cpList = Array.isArray(tx.counterparty) ? tx.counterparty : (tx.counterparty ? [tx.counterparty] : []);
        const cp = cpList[0] || null;
        const walletTypeLabel = cp ? (cp.wallet_type === 'registered_bep20' ? (isKo ? '등록 BEP-20 지갑' : 'Registered BEP-20')
            : cp.wallet_type === 'custodial_bep20' ? (isKo ? 'BEP-20 관리 지갑' : 'Custodial BEP-20')
            : cp.wallet_type === 'registered' ? (isKo ? '등록 외부 지갑' : 'Registered wallet')
            : (isKo ? 'TRC-20 관리 지갑' : 'Custodial TRC-20')) : '';
        const counterpartyLine = cp ? `
            <div style="font-size:0.6rem; color:var(--text-secondary); margin-top:2px;" title="${cpList.map(c => (c.full_name || '') + ' ' + (c.email || '') + ' (' + (c.telox_id || '') + ')').join(' | ')}">
                ${isIncoming ? (isKo ? '보낸 사람' : 'Sender') : (isKo ? '받는 사람' : 'Receiver')}:
                <span style="font-weight:600; color:var(--text-primary);">${cp.full_name || cp.email || '?'}</span>
                <span style="color:var(--text-secondary);">${cp.email ? '(' + cp.email + ')' : ''}</span>
                <span style="margin-left:4px; font-size:0.55rem; color:var(--accent-gold);">${walletTypeLabel}</span>
                ${cpList.length > 1 ? `<span style="color:var(--text-secondary); margin-left:4px;">${isKo ? '+' + (cpList.length - 1) + '개 계정' : '+' + (cpList.length - 1) + ' owner'}</span>` : ''}
            </div>` : '';
        const addrDisplay = (isIncoming ? (tx.from_address || tx.to_address || '') : (tx.to_address || ''))
            ? `<div style="font-size:0.6rem; color:var(--text-secondary); margin-top:2px;">${isIncoming ? (isKo ? '보낸 주소' : 'From') : (isKo ? '받는 주소' : 'To')}: ${isIncoming ? (tx.from_address || tx.to_address) : tx.to_address}</div>` : '';
        const gasId = `gas-${tx.id}`;
        const gasTrigger = isIncoming
            ? `<span style="font-size:0.6rem; color:var(--text-secondary);">${isKo ? '송금자 부담' : 'Sender paid'}</span>`
            : (_hashUsable ? `
                <div id="${gasId}">
                    <button class="btn-outline" style="padding:2px 6px; font-size:0.55rem; border:1px solid rgba(255,183,77,0.3); background:rgba(255,183,77,0.05); color:var(--accent-gold);" onclick="inspectOnChainFee('${tx.tx_hash}', '${gasId}')">
                        🔍 ${isKo ? '가스 확인' : 'Check Gas'}
                    </button>
                </div>
            ` : '<span style="font-size:0.65rem; color:var(--text-secondary);">N/A</span>');
        const pendingBadge = tx.pending ? `<span style="font-size:0.55rem; font-weight:700; padding:1px 6px; border-radius:8px; margin-left:4px; background:rgba(199,139,74,0.2); color:#f0c987; border:1px solid rgba(199,139,74,0.5);">${isKo ? '⏳ 매칭 대기' : '⏳ AWAITING MATCH'}</span>` : '';
        return `<tr style="border-bottom: 1px solid var(--border-light);${tx.pending ? ' background:rgba(199,139,74,0.05);' : ''}">
            <td style="padding:8px; font-size:0.65rem; color:var(--text-secondary); white-space:nowrap;">${tx.created_at ? new Date(tx.created_at).toLocaleString() : ''}</td>
            <td style="padding:8px;">
                <div style="font-weight:600;font-size:0.8rem;">${tx.full_name || 'N/A'}${pendingBadge}</div>
                <div style="font-size:0.65rem;color:var(--text-secondary)">${tx.user_email || ''}</div>
            </td>
            <td style="padding:8px;"><span style="font-size:0.65rem;font-weight:bold;color:${typeColor};text-transform:uppercase;" title="${typeHint}">${typeLabel}</span>${netBadge}</td>
            <td style="padding:8px; min-width:160px;">
                ${hashDisplay}
                ${addrDisplay}
                ${counterpartyLine}
            </td>
            <td style="padding:8px; font-size:0.7rem; color:var(--text-secondary); max-width:250px; overflow:hidden; text-overflow:ellipsis;" title="${cleanUsdtDesc(tx.description || '')}">${cleanUsdtDesc(tx.description || '')}</td>
            <td style="padding:8px; color:${typeColor}; font-weight:600;">${sign}${tx.amount.toFixed(2)} USDT</td>
            <td style="padding:8px; font-weight:500; font-size:0.75rem; color:var(--text-secondary);">${linkedFee !== null
                    ? `<span style="color:var(--accent-gold);">${linkedFee.toFixed(2)} USDT</span> <span style="font-size:0.55rem; color:var(--text-secondary);">(${linkedFeeLabel})</span>`
                    : (tx.fee > 0 ? tx.fee.toFixed(2) + ' USDT' : '-')}</td>
            <td style="padding:8px;">${gasTrigger}</td>
            <td style="padding:8px;"><span style="color:${statusColor}; font-size:0.7rem; font-weight:700; text-transform:uppercase;">${tx.status}</span></td>
        </tr>`;
    }).join('');
};

window.adminSweepAll = async function() {
    const isKo = state.currentLang === 'ko';
    if (!confirm(isKo ? '모든 회원 지갑의 USDT를 회사 지갑으로 수집(Sweep)하시겠습니까?' : 'Are you sure you want to sweep USDT from all member addresses into the corporate wallet?')) {
        return;
    }
    showToast(isKo ? '수집을 시작합니다... (이 과정은 최대 1분까지 소요될 수 있습니다)' : 'Starting sweep... (this can take up to 1 minute)', 'info');
    try {
        const resp = await fetch('/api/admin/sweep-all', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + state.token 
            }
        });
        const res = await resp.json();
        if (resp.ok) {
            if (res.errors && res.errors.length > 0) {
                console.warn('Sweep warnings/errors:', res.errors);
                showToast(isKo 
                    ? `일부 지갑 수집 성공: ${res.swept_count}개 완료. 오류/경고가 있습니다. 개발자 콘솔을 확인하세요.` 
                    : `Partial sweep: ${res.swept_count} wallets swept. There were warnings/errors. Check developer console.`, 'warning');
            } else {
                showToast(isKo 
                    ? `수집 완료! 수집된 지갑: ${res.swept_count}개` 
                    : `Sweep completed! Swept wallets count: ${res.swept_count}`, 'success');
            }
            if (window.refreshAdminDashboard) {
                await window.refreshAdminDashboard();
            }
        } else {
            showToast(res.detail || (isKo ? '수집 요청에 실패했습니다.' : 'Sweep request failed'), 'error');
        }
    } catch (e) {
        showToast(e.message, 'error');
    }
};

window.showDailySalesModal = async function() {
    const isKo = state.currentLang === 'ko';
    showToast(isKo ? '매출 통계 데이터를 불러오는 중...' : 'Loading sales statistics...');
    
    try {
        const data = await api.getDailySalesStats();
        if (!data || data.length === 0) {
            showToast(isKo ? '매출 데이터가 없습니다.' : 'No sales data available.');
            return;
        }
        
        // Open modal
        const m = document.getElementById('modal-container');
        m.innerHTML = `
            <div class="modal-backdrop">
                <div class="modal-content" style="width:95%; max-width:900px; padding:20px; background:#0f172a; border:1px solid #334155; border-radius:16px; box-shadow:0 25px 50px -12px rgba(0,0,0,0.5); position:relative;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; border-bottom:1px solid #1e293b; padding-bottom:10px;">
                        <h3 style="margin:0; font-size:1.25rem; color:white; font-weight:700; display:flex; align-items:center; gap:8px;">
                            📈 ${isKo ? '누적 총 매출액 및 일별 트렌드' : 'Cumulative Sales & Daily Trends'}
                        </h3>
                        <button class="icon-btn" onclick="closeModal()" style="font-size:1.5rem; color:#94a3b8; background:none; border:none; cursor:pointer;">&times;</button>
                    </div>
                    
                    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:12px; margin-bottom:15px;">
                        <div style="background:#1e293b; border-radius:10px; padding:10px; text-align:center;">
                            <div style="font-size:0.7rem; color:#94a3b8; margin-bottom:4px;">${isKo ? '총 누적 매출액' : 'Total Cumulative Sales'}</div>
                            <div style="font-size:1.15rem; font-weight:800; color:var(--accent-gold);">$${fmt(data[data.length - 1].cumulative_sales)}</div>
                        </div>
                        <div style="background:#1e293b; border-radius:10px; padding:10px; text-align:center;">
                            <div style="font-size:0.7rem; color:#94a3b8; margin-bottom:4px;">${isKo ? '최고 일일 매출액' : 'Peak Daily Sales'}</div>
                            <div style="font-size:1.15rem; font-weight:800; color:#10b981;">$${fmt(Math.max(...data.map(d => d.daily_sales)))}</div>
                        </div>
                        <div style="background:#1e293b; border-radius:10px; padding:10px; text-align:center;">
                            <div style="font-size:0.7rem; color:#94a3b8; margin-bottom:4px;">${isKo ? '집계 기간 (일)' : 'Tracking Duration (Days)'}</div>
                            <div style="font-size:1.15rem; font-weight:800; color:#3b82f6;">${data.length} ${isKo ? '일' : 'days'}</div>
                        </div>
                    </div>
                    
                    <div style="position:relative; width:100%; height:400px; background:#0b0f19; border:1px solid #1e293b; border-radius:12px; overflow:hidden;">
                        <canvas id="daily-sales-canvas" style="width:100%; height:100%; display:block;"></canvas>
                    </div>
                    
                    <div style="display:flex; justify-content:center; gap:20px; margin-top:15px; font-size:0.75rem; color:#94a3b8; flex-wrap:wrap;">
                        <div style="display:flex; align-items:center; gap:6px;">
                            <span style="display:inline-block; width:12px; height:12px; background:rgba(212, 175, 55, 0.2); border:2px solid var(--accent-gold); border-radius:3px;"></span>
                            <span>${isKo ? '누적 총 매출액 (좌축)' : 'Cumulative Sales (Left Axis)'}</span>
                        </div>
                        <div style="display:flex; align-items:center; gap:6px;">
                            <span style="display:inline-block; width:12px; height:12px; background:#10b981; border-radius:3px;"></span>
                            <span>${isKo ? '일별 매출액 (우축)' : 'Daily Sales (Right Axis)'}</span>
                        </div>
                        <div style="display:flex; align-items:center; gap:6px;">
                            <span style="display:inline-block; width:12px; height:2px; background:#ef4444; border-top:2px dashed #ef4444;"></span>
                            <span>${isKo ? '7일 이동 평균 (우축)' : '7-Day Moving Avg (Right Axis)'}</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        m.classList.remove('hidden');
        
        // Wait for canvas to mount
        setTimeout(() => {
            renderSalesChart(data);
        }, 100);
        
    } catch(e) {
        console.error(e);
        showToast(isKo ? '통계 데이터를 불러오지 못했습니다.' : 'Failed to load statistics.');
    }
};

function renderSalesChart(data) {
    const canvas = document.getElementById('daily-sales-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    
    // Support retina displays
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    
    const width = rect.width;
    const height = rect.height;
    
    const margin = { top: 35, right: 70, bottom: 40, left: 70 };
    const chartWidth = width - margin.left - margin.right;
    const chartHeight = height - margin.top - margin.bottom;
    
    // Find min/max values
    const maxCumulative = Math.max(...data.map(d => d.cumulative_sales)) || 1000;
    const maxDaily = Math.max(...data.map(d => Math.max(d.daily_sales, d.moving_average))) || 100;
    
    // Add 10% padding to max values for display
    const yCumMax = maxCumulative * 1.1;
    const yDailyMax = maxDaily * 1.1;
    
    let hoverIndex = -1;
    
    function draw() {
        ctx.clearRect(0, 0, width, height);
        
        // Draw grid lines & X/Y labels
        const gridLines = 5;
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 1;
        ctx.fillStyle = '#64748b';
        ctx.font = '9px Inter, sans-serif';
        ctx.textAlign = 'right';
        ctx.textBaseline = 'middle';
        
        for (let i = 0; i <= gridLines; i++) {
            const y = margin.top + (chartHeight * i) / gridLines;
            
            // Grid line
            ctx.beginPath();
            ctx.moveTo(margin.left, y);
            ctx.lineTo(width - margin.right, y);
            ctx.stroke();
            
            // Left Y-axis labels (Cumulative Sales)
            const cumVal = yCumMax - (yCumMax * i) / gridLines;
            ctx.fillText('$' + fmt(cumVal, 0), margin.left - 10, y);
            
            // Right Y-axis labels (Daily Sales / Moving Avg)
            const dailyVal = yDailyMax - (yDailyMax * i) / gridLines;
            ctx.save();
            ctx.textAlign = 'left';
            ctx.fillText('$' + fmt(dailyVal, 0), width - margin.right + 10, y);
            ctx.restore();
        }
        
        const len = data.length;
        
        // 1. Draw Cumulative Sales Area and Line (Primary scale)
        ctx.beginPath();
        for (let i = 0; i < len; i++) {
            const x = margin.left + (chartWidth * i) / (len - 1);
            const y = margin.top + chartHeight * (1 - data[i].cumulative_sales / yCumMax);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.lineTo(margin.left + chartWidth, margin.top + chartHeight);
        ctx.lineTo(margin.left, margin.top + chartHeight);
        ctx.closePath();
        
        const cumGrad = ctx.createLinearGradient(0, margin.top, 0, margin.top + chartHeight);
        cumGrad.addColorStop(0, 'rgba(212, 175, 55, 0.15)');
        cumGrad.addColorStop(1, 'rgba(212, 175, 55, 0.0)');
        ctx.fillStyle = cumGrad;
        ctx.fill();
        
        ctx.beginPath();
        for (let i = 0; i < len; i++) {
            const x = margin.left + (chartWidth * i) / (len - 1);
            const y = margin.top + chartHeight * (1 - data[i].cumulative_sales / yCumMax);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = '#D4AF37';
        ctx.lineWidth = 2.5;
        ctx.stroke();
        
        // 2. Draw Daily Sales Bars (Secondary scale)
        const barWidth = Math.max(2, (chartWidth / len) * 0.5);
        ctx.fillStyle = '#10b981';
        for (let i = 0; i < len; i++) {
            const x = margin.left + (chartWidth * i) / (len - 1) - barWidth / 2;
            const barHeight = chartHeight * (data[i].daily_sales / yDailyMax);
            const y = margin.top + chartHeight - barHeight;
            ctx.fillRect(x, y, barWidth, barHeight);
        }
        
        // 3. Draw Moving Average Line (Secondary scale)
        ctx.beginPath();
        for (let i = 0; i < len; i++) {
            const x = margin.left + (chartWidth * i) / (len - 1);
            const y = margin.top + chartHeight * (1 - data[i].moving_average / yDailyMax);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 4]);
        ctx.stroke();
        ctx.setLineDash([]);
        
        // Draw X-axis labels (Dates)
        ctx.fillStyle = '#64748b';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        const labelInterval = Math.max(1, Math.floor(len / 5));
        for (let i = 0; i < len; i += labelInterval) {
            const x = margin.left + (chartWidth * i) / (len - 1);
            const y = margin.top + chartHeight + 10;
            ctx.fillText(data[i].date, x, y);
        }
        // Always draw the last date
        if ((len - 1) % labelInterval !== 0) {
            const x = margin.left + chartWidth;
            const y = margin.top + chartHeight + 10;
            ctx.fillText(data[len - 1].date, x, y);
        }
        
        // 4. Draw Hover State
        if (hoverIndex >= 0 && hoverIndex < len) {
            const d = data[hoverIndex];
            const x = margin.left + (chartWidth * hoverIndex) / (len - 1);
            
            // Vertical indicator line
            ctx.beginPath();
            ctx.moveTo(x, margin.top);
            ctx.lineTo(x, margin.top + chartHeight);
            ctx.strokeStyle = 'rgba(255,255,255,0.15)';
            ctx.lineWidth = 1;
            ctx.stroke();
            
            // Highlight cumulative dot
            const yCum = margin.top + chartHeight * (1 - d.cumulative_sales / yCumMax);
            ctx.beginPath();
            ctx.arc(x, yCum, 5, 0, Math.PI * 2);
            ctx.fillStyle = '#D4AF37';
            ctx.fill();
            ctx.strokeStyle = 'white';
            ctx.lineWidth = 1.5;
            ctx.stroke();
            
            // Highlight moving average dot
            const yMA = margin.top + chartHeight * (1 - d.moving_average / yDailyMax);
            ctx.beginPath();
            ctx.arc(x, yMA, 4, 0, Math.PI * 2);
            ctx.fillStyle = '#ef4444';
            ctx.fill();
            ctx.strokeStyle = 'white';
            ctx.lineWidth = 1;
            ctx.stroke();
            
            // Highlight daily dot
            const yDaily = margin.top + chartHeight * (1 - d.daily_sales / yDailyMax);
            ctx.beginPath();
            ctx.arc(x, yDaily, 4, 0, Math.PI * 2);
            ctx.fillStyle = '#10b981';
            ctx.fill();
            ctx.strokeStyle = 'white';
            ctx.lineWidth = 1;
            ctx.stroke();
            
            // Tooltip box
            const isKo = state.currentLang === 'ko';
            const boxWidth = 160;
            const boxHeight = 85;
            let boxX = x + 15;
            let boxY = margin.top + 10;
            
            // Adjust box side if too close to right edge
            if (boxX + boxWidth > width - 5) {
                boxX = x - boxWidth - 15;
            }
            
            ctx.fillStyle = 'rgba(15, 23, 42, 0.95)';
            ctx.strokeStyle = '#334155';
            ctx.lineWidth = 1.5;
            
            // Draw rounded rect
            ctx.beginPath();
            if (ctx.roundRect) {
                ctx.roundRect(boxX, boxY, boxWidth, boxHeight, 8);
            } else {
                ctx.rect(boxX, boxY, boxWidth, boxHeight);
            }
            ctx.fill();
            ctx.stroke();
            
            // Tooltip text
            ctx.fillStyle = 'white';
            ctx.font = 'bold 10px Inter, sans-serif';
            ctx.textAlign = 'left';
            ctx.textBaseline = 'top';
            ctx.fillText(d.date, boxX + 10, boxY + 8);
            
            ctx.font = '9px Inter, sans-serif';
            ctx.fillStyle = '#94a3b8';
            ctx.fillText((isKo ? '누적 매출: ' : 'Cum Sales: ') + '$' + fmt(d.cumulative_sales, 2), boxX + 10, boxY + 24);
            ctx.fillText((isKo ? '일별 매출: ' : 'Daily Sales: ') + '$' + fmt(d.daily_sales, 2), boxX + 10, boxY + 40);
            ctx.fillText((isKo ? '7일 이동평균: ' : '7-Day MA: ') + '$' + fmt(d.moving_average, 2), boxX + 10, boxY + 56);
        }
    }
    
    // Mouse movement listener
    canvas.onmousemove = function(e) {
        const rect = canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        
        // Find index of closest data point
        const relativeX = mouseX - margin.left;
        const index = Math.round((relativeX / chartWidth) * (data.length - 1));
        
        if (index >= 0 && index < data.length) {
            if (hoverIndex !== index) {
                hoverIndex = index;
                draw();
            }
        } else {
            if (hoverIndex !== -1) {
                hoverIndex = -1;
                draw();
            }
        }
    };
    
    canvas.onmouseleave = function() {
        if (hoverIndex !== -1) {
            hoverIndex = -1;
            draw();
        }
    };
    
    draw();
}

window.inspectOnChainFee = async function(txHash, elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.innerHTML = '<span style="font-size:0.6rem; color:var(--text-secondary);">Loading...</span>';
    try {
        // Fetch current TRX price to display equivalent USD amount
        const trxPriceResp = await fetch('https://api.coinbase.com/v2/prices/TRX-USD/spot').catch(() => null);
        let trxPrice = 0.32; // default fallback
        if (trxPriceResp && trxPriceResp.ok) {
            const priceData = await trxPriceResp.json();
            if (priceData && priceData.data && priceData.data.amount) {
                trxPrice = parseFloat(priceData.data.amount);
            }
        }

        const resp = await fetch('https://api.trongrid.io/wallet/gettransactioninfobyid', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ value: txHash })
        });
        if (resp.ok) {
            const data = await resp.json();
            if (data && data.fee) {
                const trx = data.fee / 1_000_000;
                const usdVal = (trx * trxPrice).toFixed(2);
                const energy = data.receipt?.energy_usage_total || data.receipt?.energy_usage || 0;
                const net = data.receipt?.net_usage || 0;
                el.innerHTML = `<span style="color:var(--accent-gold); font-weight:600; font-size:0.65rem;">$${usdVal} USDT</span><br><span style="font-size:0.55rem; color:var(--text-secondary);">(${trx.toFixed(2)} TRX, ${energy} En)</span>`;
            } else {
                el.innerHTML = '<span style="font-size:0.6rem; color:var(--accent-red);">No fee data</span>';
            }
        } else {
            el.innerHTML = '<span style="font-size:0.6rem; color:var(--accent-red);">Error</span>';
        }
    } catch (e) {
        el.innerHTML = '<span style="font-size:0.6rem; color:var(--accent-red);">Failed</span>';
    }
}



