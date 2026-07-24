import database, models
from sqlalchemy import func, desc
db = database.SessionLocal()

# ALL USDT transactions system-wide
payouts = db.query(func.sum(models.UsdtTransaction.amount)).filter(models.UsdtTransaction.tx_type == 'payout').scalar() or 0
purchases_no_hash = db.query(func.sum(models.UsdtTransaction.amount)).filter(models.UsdtTransaction.tx_type == 'purchase', models.UsdtTransaction.tx_hash == None).scalar() or 0
purchases_with_hash = db.query(func.sum(models.UsdtTransaction.amount)).filter(models.UsdtTransaction.tx_type == 'purchase', models.UsdtTransaction.tx_hash != None).scalar() or 0
deposits = db.query(func.sum(models.UsdtTransaction.amount)).filter(models.UsdtTransaction.tx_type == 'deposit').scalar() or 0
withdrawals = db.query(func.sum(models.UsdtTransaction.amount)).filter(models.UsdtTransaction.tx_type == 'withdrawal').scalar() or 0

print("=== SYSTEM-WIDE USDT FLOW ===")
print("Payouts sent TO members (corporate -> member): ${:.2f}".format(float(payouts)))
print("Deposits synced (on-chain detected): ${:.2f}".format(float(deposits)))
print("Purchases with NO on-chain tx (bookkeeping only): ${:.2f}".format(float(purchases_no_hash)))
print("Purchases WITH on-chain tx: ${:.2f}".format(float(purchases_with_hash)))
print("Withdrawals by members: ${:.2f}".format(float(withdrawals)))
print("")
print("Corporate wallet SENT (payouts): ${:.2f}".format(float(payouts)))
print("Corporate wallet RECEIVED (deposits = sweeps back): ${:.2f}".format(float(deposits)))
print("Corporate wallet RECEIVED (purchases on-chain): ${:.2f}".format(float(purchases_with_hash)))
print("Corporate wallet SENT (withdrawals): ${:.2f}".format(float(withdrawals)))
print("")
net = float(deposits) + float(purchases_with_hash) - float(payouts) - float(withdrawals)
print("Corporate wallet NET: ${:.2f}".format(net))
print("Member USDT stuck on-chain (purchase never swept): ${:.2f}".format(float(purchases_no_hash)))
print("")

# Check specific members
for email in ["ajfarmllc@gmail.com", "ajfarmllc004@gmail.com"]:
    m = db.query(models.Member).filter(models.Member.email == email).first()
    if not m:
        continue
    txs = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.member_id == m.id
    ).order_by(models.UsdtTransaction.created_at).all()
    
    print("=== {} ===".format(email))
    print("crypto_wallet DB: ${:.2f}".format(float(m.crypto_wallet or 0)))
    onchain = 0
    for tx in txs:
        if tx.tx_type == "payout":
            onchain -= float(tx.amount)
        elif tx.tx_type == "deposit":
            onchain += float(tx.amount)
        elif tx.tx_type == "purchase":
            onchain -= float(tx.amount)
        elif tx.tx_type == "withdrawal":
            onchain += float(tx.amount)
        h = str(tx.tx_hash)[:12]+"..." if tx.tx_hash else "NO-HASH"
        print("  {} | {:<10} | ${:>10.2f} | hash={}".format(
            tx.created_at.strftime("%m-%d %H:%M"), tx.tx_type, float(tx.amount), h))
    print("  Net on-chain impact: ${:.2f} (positive = member has USDT)".format(onchain))
    print("")

db.close()
