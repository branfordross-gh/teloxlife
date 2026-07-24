"""
Batch Payout Script #2 - June 9, 2026
Process full wallet payout for 7 members.
Fees: 5% Center Operational Cost → Center Head, 3% Admin Fee → Branch Head
Net payout = 92% of gross wallet balance
"""
import psycopg2
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
import uuid

CONN_STR = 'postgresql://postgres:a1066727@127.0.0.1/teloxlife'
ADMIN_ID = '0c91c9d1-d6eb-4003-8c9c-f6413a197df0'

CENTER_HEADS = {
    'kingdom': '1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4',
    'baldeagle': '56a221d6-2c4a-403a-91d3-a5e7be752708',
}
BRANCH_HEAD_ID = '9f6fc345-0578-47c1-af41-7eca709ece34'

MEMBERS = [
    "ajfarmllc101@gmail.com",
    "ajfarmllc120@gmail.com",
    "ajfarmllc121@gmail.com",
    "ajfarmllc22@gmail.com",
    "usazeus107@gmail.com",
    "usazeus193@gmail.com",
    "ajfarmllc108@gmail.com",
]

def quantize(val):
    return Decimal(str(val)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def process_payouts():
    conn = psycopg2.connect(CONN_STR)
    cur = conn.cursor()
    now = datetime.now(timezone.utc)

    # First, check all members exist and show their details
    print("PRE-CHECK: Member details")
    print("="*70)
    all_ok = True
    for email in MEMBERS:
        cur.execute("SELECT id, full_name, cash_wallet, center, branch FROM members WHERE email = %s", (email,))
        row = cur.fetchone()
        if not row:
            print(f"  ❌ NOT FOUND: {email}")
            all_ok = False
        else:
            m_id, name, wallet, center, branch = row
            print(f"  {name:15s} | {email:30s} | Wallet: ${wallet:>10} | Center: {center} | Branch: {branch}")
    
    if not all_ok:
        print("\nAborting - some members not found.")
        conn.close()
        return

    print(f"\n{'='*70}")
    print("PROCESSING PAYOUTS...")
    print("="*70)

    try:
        for email in MEMBERS:
            cur.execute("SELECT id, full_name, cash_wallet, center, branch FROM members WHERE email = %s", (email,))
            row = cur.fetchone()
            m_id, name, wallet_raw, center, branch = row
            gross = quantize(wallet_raw)

            if gross <= 0:
                print(f"\nSKIP: {name} ({email}) - Wallet is $0 or negative.")
                continue

            center_fee = quantize(gross * Decimal('0.05'))
            admin_fee = quantize(gross * Decimal('0.03'))
            net_payout = quantize(gross - center_fee - admin_fee)

            print(f"\n--- {name} ({email}) ---")
            print(f"  Gross: ${gross} | Center(5%): ${center_fee} | Admin(3%): ${admin_fee} | Net: ${net_payout}")

            # 1. PayoutRequest
            payout_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO payout_requests (id, member_id, amount, status, requested_at, processed_at, admin_id, notes)
                VALUES (%s, %s, %s, 'PAID', %s, %s, %s, %s)
            """, (payout_id, str(m_id), float(net_payout), now, now, ADMIN_ID,
                  f'Batch payout: Full wallet ${gross} paid out. 5% Center Op Cost + 3% Admin Fee applied.'))

            # 2. Zero wallet + cycle fields
            cur.execute("""
                UPDATE members SET cash_wallet = 0, current_cycle_income = 0, current_cycle_sales = 0
                WHERE id = %s
            """, (str(m_id),))

            # 3. PAYOUT transaction
            cur.execute("""
                INSERT INTO transactions (id, member_id, tx_type, amount, description, created_at)
                VALUES (%s, %s, 'PAYOUT', %s, %s, %s)
            """, (str(uuid.uuid4()), str(m_id), float(-gross),
                  f'Payout Processed: Net ${net_payout} paid. 8% fees deducted: ${center_fee + admin_fee} (5% Center Operational Cost, 3% Admin Fee). Batch payout June 9, 2026.',
                  now))

            # 4. Credit Center Head (5%)
            center_key = (center or '').lower()
            center_head_id = CENTER_HEADS.get(center_key)
            if center_head_id:
                cur.execute("""
                    UPDATE members SET cash_wallet = cash_wallet + %s, accumulated_income = accumulated_income + %s
                    WHERE id = %s
                """, (float(center_fee), float(center_fee), center_head_id))
                cur.execute("""
                    INSERT INTO transactions (id, member_id, tx_type, amount, description, created_at)
                    VALUES (%s, %s, 'AGENT_FEE_INCOME', %s, %s, %s)
                """, (str(uuid.uuid4()), center_head_id, float(center_fee),
                      f'Center Operational Cost Income (5%): ${center_fee} from {email} payout ${net_payout}',
                      now))
                print(f"  Center Head ({center_key}) credited: ${center_fee}")
            else:
                print(f"  ⚠️ No Center Head for '{center}'")

            # 5. Credit Branch Head (3%)
            cur.execute("""
                UPDATE members SET cash_wallet = cash_wallet + %s, accumulated_income = accumulated_income + %s
                WHERE id = %s
            """, (float(admin_fee), float(admin_fee), BRANCH_HEAD_ID))
            cur.execute("""
                INSERT INTO transactions (id, member_id, tx_type, amount, description, created_at)
                VALUES (%s, %s, 'BRANCH_BONUS', %s, %s, %s)
            """, (str(uuid.uuid4()), BRANCH_HEAD_ID, float(admin_fee),
                  f'Branch Admin Fee Income (3%): ${admin_fee} from {email} payout ${net_payout}',
                  now))
            print(f"  Branch Head (USA Branch) credited: ${admin_fee}")

            # 6. Admin log
            cur.execute("""
                INSERT INTO admin_logs (id, admin_id, target_type, target_id, action, new_value, created_at)
                VALUES (%s, %s, 'PAYOUT_REQUEST', %s, 'APPROVE_PAYOUT', %s, %s)
            """, (str(uuid.uuid4()), ADMIN_ID, payout_id, f'PAID: {net_payout}', now))

            print(f"  ✅ Done. Wallet → $0.00")

        # Verify
        print(f"\n{'='*70}")
        print("VERIFICATION:")
        for email in MEMBERS:
            cur.execute("SELECT full_name, cash_wallet FROM members WHERE email = %s", (email,))
            r = cur.fetchone()
            print(f"  {r[0]:15s} ({email}): Wallet = ${r[1]}")

        print("\nCenter/Branch Head balances:")
        for label, hid in [("Kingdom CH", CENTER_HEADS['kingdom']), ("BaldEagle CH", CENTER_HEADS['baldeagle']), ("USA Branch BH", BRANCH_HEAD_ID)]:
            cur.execute("SELECT email, cash_wallet FROM members WHERE id = %s", (hid,))
            r = cur.fetchone()
            print(f"  {label:15s} ({r[0]}): Wallet = ${r[1]}")

        conn.commit()
        print("\n✅ All transactions committed successfully.")

    except Exception as e:
        conn.rollback()
        print(f"\n❌ ERROR - Rolled back: {e}")
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    process_payouts()
