import psycopg2
from datetime import datetime, timezone, timedelta

def verify_member(email):
    conn = psycopg2.connect('postgresql://postgres:a1066727@127.0.0.1/teloxlife')
    cur = conn.cursor()
    
    # 1. Fetch Member Details
    cur.execute("SELECT id, cash_wallet, created_at FROM members WHERE email = %s", (email,))
    member = cur.fetchone()
    if not member:
        print(f"Member {email} not found.")
        return
        
    m_id, wallet_balance, created_at = member
    print(f"--- Verification for {email} ---")
    print(f"Member ID: {m_id}")
    print(f"Wallet Balance: ${wallet_balance}")
    
    # 2. Check Probation
    days_since = (datetime.now(timezone.utc) - created_at.replace(tzinfo=timezone.utc)).days
    is_in_probation = days_since < 14
    print(f"Days since signup: {days_since}")
    print(f"Probation Status: {'IN PROBATION (No Withdrawals)' if is_in_probation else 'ELIGIBLE FOR WITHDRAWAL'}")
    
    # 3. Ledger Integrity Check
    # Assuming tx_type is COMMISSION or DAILY_BONUS
    # And we need to sum only the 'cash' portion (which is 70% of payout)
    cur.execute("SELECT amount, description FROM transactions WHERE member_id = %s AND tx_type IN ('COMMISSION', 'DAILY_BONUS')", (m_id,))
    txns = cur.fetchall()
    
    calculated_cash = 0.0
    for amount, desc in txns:
        # Cash part is 70% of total payout
        cash_part = float(amount) * 0.7
        calculated_cash += cash_part
        print(f"  Tx: ${amount} | Cash contribution: ${cash_part:.2f} | {desc}")
        
    print(f"Total calculated from ledger (70% split): ${calculated_cash:.2f}")
    
    # Simple check (not exact due to previous ledger state but helps identify patterns)
    print(f"Difference: ${abs(float(wallet_balance) - calculated_cash):.2f}")
    conn.close()

if __name__ == "__main__":
    verify_member('json4rest@gmail.com')
