"""
Additional $500 USDT purchase for json4rest@gmail.com dated today (2026-08-18)
so today's purchase total = $2500 (existing $2000 order 2e730995 + new $500).

Consistent with the real production checkout (main.py USDT branch + process_purchase)
but with NO wallet debit: the member's $2650 TRC-20 was already swept/collected and
only $2000 was recorded, so this records the missing $500 purchase on already-paid funds.
"""
import os, sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database, models, telox_logic as logic

MEMBER_EMAIL = "json4rest@gmail.com"
AMOUNT = Decimal("500.00")
USDT_RATE = Decimal("0.05")      # member fee 5%
USDT_TELOX_PCT = Decimal("0.03")
USDT_CENTER_PCT = Decimal("0.02")

def main():
    db = database.SessionLocal()
    try:
        m = db.query(models.Member).filter(models.Member.email == MEMBER_EMAIL).first()
        if not m:
            print("MEMBER NOT FOUND"); return

        # Order
        order = models.Order(
            member_id=m.id, total_amount=AMOUNT, points_earned=float(AMOUNT),
            status="COMPLETED",
            pay_usdt_wallet=AMOUNT, pay_cash_wallet=Decimal("0.00"),
            pay_new_money=Decimal("0.00"),
            fee_usdt_wallet=AMOUNT * USDT_RATE,
            fee_cash_wallet=Decimal("0.00"), fee_new_money=Decimal("0.00"),
        )
        db.add(order)
        db.flush()

        # order item: product 8 = "Telo X Plus small" $100 x 5 = $500
        p8 = db.query(models.Product).filter(models.Product.id == 8).first()
        if not p8:
            print("PRODUCT 8 NOT FOUND"); return
        db.add(models.OrderItem(order_id=order.id, product_id=8, quantity=5,
                                unit_price=p8.price, subtotal=AMOUNT))

        # USDT record (no wallet movement: funds already collected via sweep of $2650)
        db.add(models.UsdtTransaction(
            member_id=m.id, tx_type="purchase", amount=AMOUNT,
            fee=AMOUNT * USDT_RATE, status="completed",
            to_address="TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu",
            from_address=m.usdt_deposit_address or "user_wallet",
            description=f"USDT purchase portion - Order #{str(order.id)[:8]} (records missing $500 of already-swept $2650)"
        ))

        # Ledger rows mirroring production checkout USDT branch
        db.add(models.Transaction(
            member_id=m.id, order_id=order.id, tx_type="USDT_TELOX_FEE",
            amount=-AMOUNT * USDT_TELOX_PCT, description="3% TeloX Fee for USDT portion"
        ))
        db.add(models.Transaction(
            member_id=m.id, order_id=order.id, tx_type="USDT_CENTER_FEE",
            amount=-AMOUNT * USDT_CENTER_PCT, description="2% Center Fee for USDT portion"
        ))
        if m.center:
            center_head = db.query(models.Member).filter(
                models.Member.center.ilike(m.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = AMOUNT * USDT_CENTER_PCT
                center_head.cash_wallet = (center_head.cash_wallet or Decimal("0")) + center_fee
                center_head.accumulated_income = (center_head.accumulated_income or Decimal("0")) + center_fee
                db.add(models.Transaction(
                    member_id=center_head.id, order_id=order.id, tx_type="AGENT_FEE_INCOME",
                    amount=center_fee,
                    description=f"Center Operational Cost Income: ${center_fee:.2f} from {MEMBER_EMAIL} USDT repurchase portion ${AMOUNT:.2f}"
                ))
        db.flush()

        # Full MLM/dividend pipeline (identical path to the $2000 order)
        logic.process_purchase(m, float(AMOUNT), db, order=order)
        db.add(models.Transaction(
            member_id=m.id, order_id=order.id, tx_type="PURCHASE",
            amount=AMOUNT, description=f"Repurchase USDT portion - Order #{str(order.id)[:8]}"
        ))

        db.commit()

        n_tx = db.query(models.Transaction).filter(models.Transaction.order_id == order.id).count()
        n_div = db.query(models.Transaction).filter(
            models.Transaction.order_id == order.id,
            models.Transaction.tx_type == "DAILY_DIVIDEND",
            models.Transaction.amount > 0
        ).count()
        print("COMMITTED $500 USDT purchase for json4rest@gmail.com")
        print("Order:", order.id)
        print(f"total={float(order.total_amount):.2f} pay_usdt={float(order.pay_usdt_wallet):.2f} "
              f"fee_usdt={float(order.fee_usdt_wallet):.2f} status={order.status}")
        print(f"crypto_wallet: {float(m.crypto_wallet or 0):.2f} "
              f"(unchanged - no further debit) | accumulated_sales: {float(m.accumulated_sales):.2f} "
              f"| current_cycle_sales: {float(m.current_cycle_sales or 0):.2f} | rank: {m.rank}")
        print(f"tx rows in order: {n_tx} (incl. {n_div} positive DAILY_DIVIDEND)")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()