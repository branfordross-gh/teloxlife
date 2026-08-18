window.showUsdtWalletGuide = function() {
    const isKo = state.currentLang === 'ko';
    const m = document.getElementById('modal-container');
    
    const html = `
    <div class="modal-backdrop">
        <div class="modal-content" style="max-height:90vh; overflow-y:auto; width:95%; max-width:680px; padding:0; border-radius:12px; background:linear-gradient(160deg, #0f1923 0%, #162230 100%);">
            <button class="modal-close" onclick="closeModal()" style="position:absolute;top:12px;right:16px;z-index:10;background:none;border:none;color:var(--text-secondary);font-size:1.5rem;cursor:pointer;">&times;</button>
            
            <div style="padding:30px 28px 20px; border-bottom:1px solid rgba(255,255,255,0.06); text-align:center; background:linear-gradient(135deg, rgba(59,130,246,0.08) 0%, rgba(0,0,0,0) 60%);">
                <div style="font-size:2.2rem; margin-bottom:6px;">💳</div>
                <div style="font-size:1.35rem; font-weight:800; letter-spacing:-0.5px; color:white;">${isKo ? 'TeloX USDT 지갑 이용 가이드' : 'TeloX USDT Wallet Guide'}</div>
                <div style="font-size:0.75rem; color:var(--text-secondary); margin-top:4px;">${isKo ? 'USDT(TRC-20 & BEP-20)를 쉽고 안전하게 이용하는 방법' : 'How to use USDT (TRC-20 & BEP-20) easily and safely'}</div>
            </div>

            <div style="padding:24px 28px 28px; font-size:0.85rem; line-height:1.7; color:var(--text-primary);">
                
                <!-- Section 1: What is USDT -->
                <div style="margin-bottom:22px;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                        <span style="background:rgba(59,130,246,0.15); color:#60a5fa; width:24px; height:24px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:0.7rem; font-weight:700; flex-shrink:0;">1</span>
                        <div style="font-weight:700; font-size:0.9rem; color:white;">${isKo ? 'USDT란 무엇인가요?' : 'What is USDT?'}</div>
                    </div>
                    <p style="margin:0 0 0 32px; color:var(--text-secondary);">
                        ${isKo 
                            ? 'USDT는 1 USDT = 1 USD(미국 달러)의 가치를 가지는 디지털 달러입니다. TRC-20은 트론(Tron) 네트워크에서 발행된 USDT로, 전 세계에서 가장 널리 사용되는 방식입니다. 일반 은행 송금처럼 생각하시면 됩니다 — 단, 24시간 365일 즉시 도착하고 수수료가 매우 저렴합니다.'
                            : 'USDT is a digital dollar where 1 USDT = 1 USD. TRC-20 refers to USDT issued on the Tron network — the most widely used standard worldwide. Think of it like a bank transfer, but it arrives instantly 24/7 with very low fees.'
                        }
                    </p>
                </div>

                <!-- Section 2: Getting USDT -->
                <div style="margin-bottom:22px;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                        <span style="background:rgba(34,197,94,0.15); color:#4ade80; width:24px; height:24px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:0.7rem; font-weight:700; flex-shrink:0;">2</span>
                        <div style="font-weight:700; font-size:0.9rem; color:white;">${isKo ? 'USDT 준비하기' : 'Getting USDT'}</div>
                    </div>
                    <div style="margin:6px 0 0 32px; color:var(--text-secondary);">
                        <p style="margin:0 0 8px;">${isKo ? 'USDT를 구매하려면 거래소 앱이 필요합니다. 아래 방법 중 하나를 선택하세요.' : 'You need a crypto exchange app to buy USDT. Choose one of:'}</p>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px;">
                            <span style="background:rgba(255,255,255,0.06); padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">🇰🇷 ${isKo ? '업비트 (Upbit)' : 'Upbit'}</span>
                            <span style="background:rgba(255,255,255,0.06); padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">🇰🇷 ${isKo ? '빗썸 (Bithumb)' : 'Bithumb'}</span>
                            <span style="background:rgba(255,255,255,0.06); padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">🌏 Binance</span>
                            <span style="background:rgba(255,255,255,0.06); padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">🌏 Bybit</span>
                            <span style="background:rgba(255,255,255,0.06); padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">🌏 OKX</span>
                        </div>
                        <p style="margin:0 0 4px;"><strong style="color:white;">${isKo ? '거래소에서 USDT 보내는 방법 (TRC-20):' : 'How to send USDT from an exchange (TRC-20):'}</strong></p>
                        <ol style="margin:4px 0 0; padding-left:18px;">
                            <li style="margin-bottom:4px;">${isKo ? '거래소 앱에서 USDT를 구매하거나 입금하세요.' : 'Buy or deposit USDT on the exchange app.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '출금 / 보내기 메뉴를 선택하세요.' : 'Go to the withdraw / send menu.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '네트워크를 반드시 <strong style="color:var(--accent-gold);">TRC-20 (Tron)</strong>으로 선택하세요.' : 'Make sure to select <strong style="color:var(--accent-gold);">TRC-20 (Tron)</strong> as the network.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '받는 주소에 아래 표시된 <strong style="color:var(--accent-green);">TeloX 입금 주소</strong>를 입력하세요.' : 'Paste your <strong style="color:var(--accent-green);">TeloX deposit address</strong> shown below as the recipient address.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '금액을 입력하고 출금을 확인하세요. 보통 1~5분 내에 도착합니다.' : 'Enter the amount and confirm. It usually arrives in 1–5 minutes.'}</li>
                        </ol>
                        <p style="margin:8px 0 0; background:rgba(255,183,77,0.08); padding:8px 10px; border-radius:6px; border-left:3px solid var(--accent-gold); font-size:0.78rem;">
                            <span style="color:var(--accent-gold);">⚠️ ${isKo ? '주의' : 'Important'}:</span> 
                            ${isKo 
                                ? '반드시 네트워크를 <strong>TRC-20</strong>으로 선택하세요. 다른 네트워크(ERC-20, BEP-20 등)로 보내면 자금이 손실될 수 있습니다.'
                                : 'Always select <strong>TRC-20</strong> as the network. Sending via other networks (ERC-20, BEP-20, etc.) may result in permanent loss of funds.'
                            }
                        </p>
                    </div>
                </div>

                <!-- Section 3: Depositing -->
                <div style="margin-bottom:22px;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                        <span style="background:rgba(34,197,94,0.15); color:#4ade80; width:24px; height:24px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:0.7rem; font-weight:700; flex-shrink:0;">3</span>
                        <div style="font-weight:700; font-size:0.9rem; color:white;">${isKo ? '입금하기 (TeloX 계정 충전)' : 'Deposit to Your TeloX Account'}</div>
                    </div>
                    <div style="margin:6px 0 0 32px; color:var(--text-secondary);">
                        <p style="margin:0 0 6px;">${isKo 
                            ? '아래 "TeloX USDT TRC20 Deposit Address" 섹션에 있는 주소가 바로 <strong>회원님의 전용 입금 주소</strong>입니다.'
                            : 'The address shown in the "TeloX USDT TRC20 Deposit Address" section below is your <strong>personal deposit address</strong>.'}
                        </p>
                        <ul style="margin:0 0 0; padding-left:18px;">
                            <li style="margin-bottom:4px;">${isKo ? '이 주소는 변경되지 않으며, 언제든지 같은 주소로 입금할 수 있습니다.' : 'This address is permanent — you can use it anytime for future deposits.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '입금이 확인되면 자동으로 회원님의 계정에 USDT 잔액이 반영됩니다.' : 'Once the deposit is confirmed, your USDT balance will be updated automatically.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '보통 1~5분 정도 소요되며, 많은 트래픽이 있을 경우 최대 30분까지 걸릴 수 있습니다.' : 'It usually takes 1–5 minutes, but can take up to 30 minutes during high network traffic.'}</li>
                        </ul>
                    </div>
                </div>

                <!-- Section 4: Withdrawals -->
                <div style="margin-bottom:22px;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                        <span style="background:rgba(239,68,68,0.15); color:#f87171; width:24px; height:24px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:0.7rem; font-weight:700; flex-shrink:0;">4</span>
                        <div style="font-weight:700; font-size:0.9rem; color:white;">${isKo ? '출금하기 (USDT 보내기)' : 'Withdraw (Send USDT Out)'}</div>
                    </div>
                    <div style="margin:6px 0 0 32px; color:var(--text-secondary);">
                        <p style="margin:0 0 6px;">${isKo 
                            ? 'USDT를 자신의 개인 지갑이나 다른 거래소로 보낼 수 있습니다.'
                            : 'You can send USDT to your personal wallet or another exchange.'}
                        </p>
                        <ol style="margin:0 0 6px; padding-left:18px;">
                            <li style="margin-bottom:4px;">${isKo ? '"USDT 출금" 섹션에서 보낼 금액과 받는 주소(TRC-20 <strong style="color:var(--accent-gold);">T...</strong> 또는 BEP-20 <strong style="color:var(--accent-gold);">0x...</strong>)를 입력하세요.' : 'Enter the amount and recipient address (TRC-20 <strong style="color:var(--accent-gold);">T...</strong> or BEP-20 <strong style="color:var(--accent-gold);">0x...</strong>) in the "USDT Withdraw" section.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '받는 주소의 네트워크는 회원님이 보유한 지갑 네트워크와 일치해야 합니다.' : 'The address network must match a wallet network you hold.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '재확인 절차를 거치면 즉시 실행되며, <strong>회사 지갑 → 내 지갑 → 외부 지갑</strong> 순으로 자동 전송됩니다.' : 'After the confirm step it runs instantly, routing automatically <strong>corporate → your wallet → external wallet</strong>.'}</li>
                        </ol>
                        <div style="background:rgba(34,197,94,0.06); padding:8px 10px; border-radius:6px; border-left:3px solid #4ade80; font-size:0.78rem;">
                            <span style="color:#4ade80;">📌 ${isKo ? '수수료 안내' : 'Fee Info'}:</span> 
                            ${isKo 
                                ? '외부 출금은 2단계(회사 지갑 → 내 지갑 → 외부 지갑)로 진행됩니다.<br>· <strong>출금 수수료:</strong> 첫 회 <strong>$5</strong> / 이후 <strong>$3</strong><br>· <strong>가스 수수료:</strong> <strong>$7</strong> (TRC-20) / <strong>$1.50</strong> (BEP-20)<br>· <strong>최소 출금 금액:</strong> <strong>$100</strong>'
                                : 'External withdrawals route in 2 steps (corporate → your wallet → external).<br>· <strong>Withdrawal fee:</strong> <strong>$5</strong> first time / <strong>$3</strong> after<br>· <strong>Gas fee:</strong> <strong>$7</strong> (TRC-20) / <strong>$1.50</strong> (BEP-20)<br>· <strong>Minimum withdrawal:</strong> <strong>$100</strong>'
                            }
                        </div>
                    </div>
                </div>

                <!-- Section 5: Security -->
                <div style="margin-bottom:12px;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                        <span style="background:rgba(168,85,247,0.15); color:#c084fc; width:24px; height:24px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:0.7rem; font-weight:700; flex-shrink:0;">5</span>
                        <div style="font-weight:700; font-size:0.9rem; color:white;">${isKo ? '안전 수칙' : 'Safety Tips'}</div>
                    </div>
                    <div style="margin:6px 0 0 32px; color:var(--text-secondary); font-size:0.82rem;">
                        <ul style="margin:0; padding-left:18px;">
                            <li style="margin-bottom:4px;">${isKo ? '<strong style="color:white;">입금 주소를 공유하지 마세요.</strong> TeloX USDT 입금 주소는 오직 회원님의 계정 충전을 위한 것입니다.' : '<strong style="color:white;">Don\'t share your deposit address publicly.</strong> It is for funding your own TeloX account.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '<strong style="color:white;">항상 TRC-20 네트워크를 선택</strong>하세요. 다른 네트워크로 보내면 자금을 되찾을 수 없습니다.' : '<strong style="color:white;">Always select TRC-20 network.</strong> Funds sent via other networks cannot be recovered.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '<strong style="color:white;">출금 주소를 신중히 확인</strong>하세요. 주소는 한 글자도 틀리면 안 됩니다.' : '<strong style="color:white;">Double-check withdrawal addresses.</strong> A single wrong character means lost funds.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '<strong style="color:white;">소액으로 먼저 테스트</strong>하세요. 처음 보내시는 경우 1 USDT 정도로 테스트 송금해보는 것을 권장합니다.' : '<strong style="color:white;">Test with a small amount first.</strong> We recommend sending 1 USDT as a test if it\'s your first time.'}</li>
                            <li style="margin-bottom:4px;">${isKo ? '<strong style="color:white;">TeloX는 절대 비밀번호나 개인키를 묻지 않습니다.</strong> 누군가 이를 요구하면 사기입니다.' : '<strong style="color:white;">TeloX will never ask for your password or private keys.</strong> Anyone asking is a scammer.'}</li>
                        </ul>
                    </div>
                </div>

                <!-- FAQ section -->
                <div style="margin-top:20px; padding-top:18px; border-top:1px solid rgba(255,255,255,0.06);">
                    <div style="font-weight:700; font-size:0.9rem; color:white; margin-bottom:12px;">❓ ${isKo ? '자주 묻는 질문' : 'FAQ'}</div>

                    <div style="margin-bottom:10px;">
                        <div style="font-weight:600; color:white; margin-bottom:3px;">Q. ${isKo ? '최소 입금액이 있나요?' : 'Is there a minimum deposit amount?'}</div>
                        <div style="color:var(--text-secondary); font-size:0.8rem; padding-left:14px;">
                            ${isKo ? '최소 금액은 없지만, 거래소 출금 수수료(보통 1~2 USDT)를 고려하여 10 USDT 이상을 권장합니다.' : 'There is no minimum, but considering exchange withdrawal fees (usually 1–2 USDT), we recommend at least 10 USDT.'}
                        </div>
                    </div>
                    <div style="margin-bottom:10px;">
                        <div style="font-weight:600; color:white; margin-bottom:3px;">Q. ${isKo ? '입금이 오래 걸리면 어떻게 하나요?' : 'What if my deposit takes too long?'}</div>
                        <div style="color:var(--text-secondary); font-size:0.8rem; padding-left:14px;">
                            ${isKo ? '먼저 트론 스캔(tronscan.org)에서 거래가 있는지 확인하세요. 거래가 확인되었는데도 반영되지 않으면 고객센터로 문의해 주세요.' : 'First check if the transaction exists on tronscan.org. If the TX is confirmed but not credited, please contact support.'}
                        </div>
                    </div>
                    <div style="margin-bottom:10px;">
                        <div style="font-weight:600; color:white; margin-bottom:3px;">Q. ${isKo ? '출금은 얼마나 걸리나요?' : 'How long do withdrawals take?'}</div>
                        <div style="color:var(--text-secondary); font-size:0.8rem; padding-left:14px;">
                            ${isKo ? '신청 즉시 처리되어 블록체인에 전송됩니다. 전송 후 보통 1~10분 내에 도착합니다.' : 'Processed instantly on request and broadcast to the blockchain. It usually arrives within 1–10 minutes after sending.'}
                        </div>
                    </div>
                    <div>
                        <div style="font-weight:600; color:white; margin-bottom:3px;">Q. ${isKo ? '잘못된 주소로 보냈어요. 되돌릴 수 있나요?' : 'I sent to the wrong address. Can it be reversed?'}</div>
                        <div style="color:var(--text-secondary); font-size:0.8rem; padding-left:14px;">
                            ${isKo ? '블록체인 거래는 되돌릴 수 없습니다. 항상 주소를 신중히 확인해 주세요.' : 'Blockchain transactions are irreversible. Always double-check addresses carefully.'}
                        </div>
                    </div>
                </div>

                <div style="margin-top:24px; text-align:center;">
                    <button class="btn-primary" onclick="closeModal()" style="padding:10px 32px; font-size:0.85rem;">${isKo ? '확인했습니다' : 'Got it!'}</button>
                </div>
            </div>
        </div>
    </div>`;

    m.innerHTML = html;
    m.classList.remove('hidden');
};

window.copyText = function(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).catch(() => {});
    } else {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
    }
    const isKo = state.currentLang === 'ko';
    const btn = event?.target?.closest('button');
    if (btn) {
        const orig = btn.innerHTML;
        btn.innerHTML = '✅ ' + (isKo ? '복사됨' : 'Copied!');
        setTimeout(() => { btn.innerHTML = orig; }, 2000);
    }
};
