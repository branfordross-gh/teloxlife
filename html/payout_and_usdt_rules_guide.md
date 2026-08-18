# Payout & USDT Fee Rules Documentation
This document contains the developer handoff notes and user/admin guides for the optimized TeloX USDT fee structure and payout flow.

---

## Part 1: Developer Handoff (English Only)

### 1. Changed Files Reference
* **Backend API Files:**
  * `/var/www/teloxlife/api/main.py`: Handles `/api/wallet/summary` (payout availability), `/api/wallet/request-payout`, and `/api/admin/payouts/{payout_id}/process` (bookkeeping and distribution logic).
  * `/var/www/teloxlife/api/usdt_wallet.py`: Handles withdrawal calculations and transaction synchronization list logic.
* **Frontend Web Files:**
  * `/var/www/teloxlife/html/i18n.js`: Dynamic language localization keys.
  * `/var/www/teloxlife/html/wallet.js`: Client-side rendering for "Current Wallet" payouts and request modals.
  * `/var/www/teloxlife/html/usdt_wallet.js`: Client-side rendering for USDT withdrawals and disclosures.
  * `/var/www/teloxlife/html/admin.js`: Admin dashboard displays and TRX-to-USD conversion handler.

---

### 2. Core Logic Architectures

#### A. Dual-Route Payout Calculations
The system automatically splits payout requests based on whether the member has an approved TeloX system-issued wallet (`usdt_deposit_address` exists and `usdt_wallet_status == 'APPROVED'`).

```mermaid
graph TD
    A[Member Clicks Request Payout] --> B{Has Approved On-Chain Wallet?}
    B -- Yes: USDT Route --> C[Deduct 8% Total Fee: 5% Admin, 3% Center]
    B -- No: Cash Route --> D[Deduct 10% Total Fee: 7% Admin/Exchange, 3% Center]
    C --> E[Require registered receiving address]
    D --> F[No receiving address required]
    E --> G[Payout processed on-chain automatically]
    F --> H[Payout processed manually by Admin]
```

* **USDT Route (8% Fee Factor: `0.92`):**
  * Gross amount calculated as `payout_amount / 0.92`.
  * Deducts the gross amount from the member's `cash_wallet`.
  * Approving the payout initiates a secure backend API call to `/wallet/withdraw` (index 6, corporate wallet) to transfer the net amount directly to the member's registered `usdt_wallet_address`.
  * Credits the Center Head with 3% of the gross deduction.
* **Cash/USD Route (10% Fee Factor: `0.90`):**
  * Gross amount calculated as `payout_amount / 0.90`.
  * Deducts the gross amount from the member's `cash_wallet`.
  * Does not initiate an on-chain transfer; the admin pays the member manually (off-chain bank transfer, check, cash, etc.).
  * Credits the Center Head with 3% of the gross deduction.

#### B. UTC Timezone Alignment
SQLAlchemy naive database datetimes previously serialized without timezone flags, causing browsers to interpret UTC raw times as local times. We introduced `format_dt()` to ensure all ISO datetime formats serialize with explicit UTC timezone markers:
```python
def format_dt(dt):
    from datetime import timezone
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()
```
Frontend calls to `new Date(dt).toLocaleString()` now automatically shift date displays to the user's/admin's local timezone.

#### C. CORS-Friendly TRX price resolution
Admin dashboard previously queried Binance for real-time TRX prices, triggering CORS blocks and geographical restrictions (`451 Unavailable for Legal Reasons`) inside the US. This was replaced with the Coinbase spotlight API:
```javascript
const trxPriceResp = await fetch('https://api.coinbase.com/v2/prices/TRX-USD/spot').catch(() => null);
// Extracts: parseFloat(priceData.data.amount)
```
This is CORS-enabled and legal worldwide.

#### D. 2-Step External Withdrawal Routing (enforced)
External withdrawals NEVER leave the corporate wallet directly to an external address. Every external transfer routes through the member's own custodial wallet:

```
corporate wallet (index 6)
    → (step 1: USDT)  member's custodial wallet (usdt_deposit_address / usdt_bep20_deposit_address)
    → (step 2: USDT)  external destination address
```

* **Step 1:** `two_step_external_withdraw()` broadcasts USDT from the corporate wallet (network index 6) to the member's custodial wallet.
* **Gas funding:** if the member's custodial wallet lacks native gas to broadcast, the corporate wallet funds it first — **45 TRX** on TRC-20 (`/wallet/send-trx`) or **0.001 BNB** on BEP-20 (`/wallet/bep20/send-bnb`).
* **Step 2:** the member's custodial wallet broadcasts out using its own derivation index (`usdt_derivation_index` / `usdt_bep20_derivation_index`) to the external `to_address`.
* **Failure handling:** if step 2 fails, the member wallet is swept back to corporate (`/wallet/sweep`) and the member is fully refunded.
* **Flat fees (per withdrawal, no percentage):**
  * Withdrawal fee: **$5.00** first external withdrawal, **$3.00** subsequent (`EXTERNAL_FEE_FIRST` / `EXTERNAL_FEE_SUBSEQUENT`).
  * Gas fee: **$7.00** per TRC-20 withdrawal, **$1.50** per BEP-20 withdrawal (`GAS_FEE_TRC20_USDT` / `GAS_FEE_BEP20_USDT`).
  * The gas fee is deducted from the member's `crypto_wallet` first, falling back to `cash_wallet` (`_charge_member_gas_fee`).
  * Minimum withdrawal: **$100.00 USDT** (`MIN_EXTERNAL_WITHDRAWAL_AMOUNT`).
* **Entry points:** member `/api/wallet/usdt-withdraw` and admin `/api/admin/usdt-withdrawals/{tx_id}/process` both enforce 2-step routing.

---

## Part 2: Admin & User Guide (English)

### 1. Payout Requests (Cash vs. USDT)
* **USDT Payouts:**
  * **Fee:** 8% total fee (5% Admin Fee, 3% Center Operational Fee).
  * **Trigger:** Available only if you request and receive approval for a TeloX-issued system wallet. 
  * **Processing:** Handled automatically on-chain directly to the member's registered external wallet address on approval.
* **Real Cash Payouts:**
  * **Fee:** 10% total fee (5% Admin Fee + 2% USD Cash Exchange Fee, 3% Center Operational Fee).
  * **Trigger:** Applies if you choose not to request a TeloX-issued system wallet.
  * **Processing:** Admin marks the payout request as PAID and processes the funds manually outside the system.

### 2. On-Chain USDT Withdrawals (External Wallets)
* **Rule:** Flat fees — no percentage. Withdrawals route in **2 steps**: corporate wallet → your custodial wallet → external destination (never direct from corporate).
* **Withdrawal fee:** **$5.00 USDT** (first external withdrawal) / **$3.00 USDT** (subsequent).
* **Gas fee:** **$7.00 USDT** per TRC-20 withdrawal, **$1.50 USDT** per BEP-20 withdrawal.
  * If your custodial wallet lacks native gas, the corporate wallet funds it (45 TRX / 0.001 BNB) so the transfer can complete.
* **Minimum withdrawal:** **$100.00 USDT**.
* **Processing:** Executed automatically and instantly on request (no manual approval). Supports both TRC-20 (T...) and BEP-20 (0x...) destinations.

---

## Part 3: 관리자 및 회원 가이드 (Korean / 한국어)

### 1. 수당 출금 신청 규정 (현금 vs. USDT)
* **USDT 자동 출금:**
  * **수수료:** 총 8% (본사 관리비 5% + 센터 운영비 3%).
  * **자격 조건:** TeloX 시스템 전용 지갑을 신청하여 승인(APPROVED)받은 회원에 한해 적용됩니다.
  * **지급 방식:** 관리자 승인 시 본사 법인 지갑에서 회원의 개인 외부 지갑 주소로 **USDT (TRC-20)**가 온체인 상으로 자동 전송됩니다.
* **실제 현금(USD $) 출금:**
  * **수수료:** 총 10% (기본 수수료 8% + 현금 환전 및 송금 수수료 2% 추가).
  * **자격 조건:** TeloX 시스템 전용 지갑을 발급받지 않은 회원은 자동으로 현금 출금으로 처리됩니다.
  * **지급 방식:** 관리자가 승인 후 은행 송금 등 외부 수동 방식으로 실제 현금(USD $)을 회원에게 지급합니다.

> [!TIP]
> **출금 수수료 절감 방법:**
> 현금 출금 시 적용되는 10% 수수료를 8%로 낮추려면, 출금 탭에서 **'TeloX 전용 온체인 지갑 발급 요청'**을 완료한 뒤 승인이 나면 출금을 신청하십시오.

### 2. 온체인 USDT 출금 (외부 지갑으로 송금)
* **수수료 규정:** 비율이 아닌 **정액제**이며, 모든 외부 송금은 **2단계**(법인 지갑 → 회원 보유 지갑 → 외부 지갑)로 진행됩니다. 법인 지갑에서 외부 주소로 직접 나가지 않습니다.
* **출금 수수료:** 첫 외부 출금 **$5.00 USDT** / 이후 **$3.00 USDT**.
* **가스 수수료:** TRC-20 출금 건당 **$7.00 USDT**, BEP-20 출금 건당 **$1.50 USDT**.
  * 회원 보유 지갑의 네이티브 가스가 부족하면 법인 지갑이 가스를 지원(45 TRX / 0.001 BNB)하여 전송이 완료됩니다.
* **최소 출금 금액:** **$100.00 USDT**.
* **지급 방식:** 별도 승인 없이 신청 즉시 자동 처리되며, TRC-20(T...) 및 BEP-20(0x...) 목적지를 모두 지원합니다.
