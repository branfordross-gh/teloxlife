# USDT Outside Wallet Withdrawal Fee Strategies

To protect the platform and provide a professional user experience, we must insulate users from the technical complexities of TRON resources (Energy, Bandwidth, TRX burn rates). 

Here are the two best options to control fees for outside wallet withdrawals:

---

## 📋 Option 1: Completely Stable Flat Fees (Recommended)
We charge a fixed, predictable fee depending only on whether the recipient's wallet is new or already active.

* **Existing USDT Wallet:** **$3.00 USDT** flat fee
* **New Wallet (Not Active):** **$5.00 USDT** flat fee

### How the Math Works:

| Scenario | Energy Used | Network Cost | User Fee | Platform Net Profit |
|---|---|---|---|---|
| **Transfer to Existing (With Energy)** | 32,000 | ~$0.11 | **$3.00** | **+$2.89** (Profit) |
| **Transfer to New (With Energy)** | 65,000 | ~$0.11 | **$5.00** | **+$4.89** (Profit) |
| **Transfer to Existing (No Energy)** | 32,000 | ~$4.31 | **$3.00** | *-$1.31* (Small Loss) |
| **Transfer to New (No Energy)** | 65,000 | ~$8.76 | **$5.00** | *-$3.76* (Small Loss) |

> [!TIP]
> **Why this is best:** Users see a clean, consistent fee ($3.00 or $5.00) which looks like a major exchange (e.g., Binance, KuCoin). Since most transactions run on free staked energy, the high-profit transactions will easily cover any temporary losses if energy runs out.

---

## 📊 Option 2: Hybrid Dynamic Fee (Safeguard)
The fee is low ($3.00 / $5.00) when the corporate wallet has energy, but automatically increases to cover actual TRX burn costs if energy is depleted.

* **If Corporate Wallet HAS Energy:**
  * Existing Wallet: **$3.00 USDT**
  * New Wallet: **$5.00 USDT**
* **If Corporate Wallet HAS NO Energy:**
  * Existing Wallet: **$5.50 USDT** (covers $4.31 network cost)
  * New Wallet: **$10.00 USDT** (covers $8.76 network cost)

### Code Implementation (Option 1 - Clean & Stable):
```python
def get_withdrawal_flat_fee_for_address(to_address: str) -> Decimal:
    """Calculate a stable, predictable fee for the member.
    - Existing USDT Address: $3.00 flat fee (under 3% of $100)
    - New/Unactivated Address: $5.00 flat fee (under 5% of $100)
    This keeps the fee stable and protects the user experience."""
    has_usdt = check_address_has_usdt(to_address)
    if has_usdt:
        return Decimal("3.00")
    else:
        return Decimal("5.00")
```

---

## ✅ Final Implemented Model (supersedes Options 1 & 2 above)

**2-step routing + flat fees.** Every external withdrawal routes `corporate wallet → member's custodial wallet → external destination` (never direct from the corporate wallet). Fees are 100% flat and predictable:

| Fee | Amount |
|---|---|
| Withdrawal fee (first) | **$5.00 USDT** |
| Withdrawal fee (subsequent) | **$3.00 USDT** |
| Gas fee (per TRC-20 withdrawal) | **$7.00 USDT** |
| Gas fee (per BEP-20 withdrawal) | **$1.50 USDT** |
| Minimum withdrawal | **$100.00 USDT** |

**Gas handling (operational, not charged separately):**
- When the member's custodial wallet lacks native gas, the corporate wallet funds it — **45 TRX** (TRC-20) / **0.001 BNB** (BEP-20) — so the step-2 hop can broadcast. These flat gas fees cover that outflow.
- A flat gas fee (rather than a variable % based on live gas price) is intentional: users are encouraged to batch larger amounts into a single transaction.
- The gas fee is deducted from the member's `crypto_wallet` first, falling back to `cash_wallet`.

**About Option 1's "new vs existing" logic:** the OLD `get_withdrawal_flat_fee_for_address()` model (new wallet = $5, existing = $3) is **no longer used**. The implemented `get_external_withdrawal_fee()` in `/var/www/teloxlife/api/usdt_wallet.py` uses member history instead: first-ever external withdrawal = $5, all subsequent = $3. The $5 / $10 TRX-burn energy floors from the older docs are also obsolete.
