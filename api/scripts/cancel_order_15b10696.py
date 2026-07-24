"""
Cancel Order #15b10696 for ajfarmllc108@gmail.com ($5,000 purchase on 2026-06-18).
This script replicates the admin_update_order cancellation logic from main.py.
"""
import sys, os
sys.path.insert(0, '/var/www/teloxlife/api')

from database import SessionLocal
import models
import telox_logic as logic
from decimal import Decimal

ORDER_ID = '15b10696-b9b8-4006-92c8-67b9692212a1'

def run():
    db = SessionLocal()
    try:
        order = db.query(models.Order).filter(models.Order.id == ORDER_ID).first()
        if not order:
            print("Order not found!"); return
        if order.status != 'COMPLETED':
            print(f"Order is already {order.status}, not COMPLETED. Aborting."); return

        member = db.query(models.Member).filter(models.Member.id == order.member_id).first()
        purchase_amount = Decimal(str(order.total_amount))

        print("="*80)
        print("BEFORE CANCELLATION")
        print("="*80)
        print(f"  Order:                  {ORDER_ID[:8]} | ${order.total_amount} | {order.status}")
        print(f"  Member:                 {member.email}")
        print(f"  accumulated_sales:      ${member.accumulated_sales}")
        print(f"  current_cycle_sales:    ${member.current_cycle_sales}")
        print(f"  current_cycle_income:   ${member.current_cycle_income}")
        print(f"  highest_purchase:       ${member.highest_purchase}")
        print(f"  cash_wallet:            ${member.cash_wallet}")
        print(f"  telox_coins:            {member.telox_coins}")
        print(f"  rank:                   {member.rank}")

        # --- BEGIN CANCELLATION (mirrors main.py admin_update_order) ---
        order.status = 'CANCELLED'

        # 1. Roll back purchaser fields
        member.accumulated_sales = max(Decimal('0'), (member.accumulated_sales or Decimal('0')) - purchase_amount)
        member.current_cycle_sales = max(Decimal('0'), (member.current_cycle_sales or Decimal('0')) - purchase_amount)

        # Re-evaluate highest_purchase
        remaining_orders = db.query(models.Order).filter(
            models.Order.member_id == member.id,
            models.Order.status == 'COMPLETED',
            models.Order.id != order.id
        ).order_by(models.Order.total_amount.desc()).first()
        member.highest_purchase = Decimal(str(remaining_orders.total_amount)) if remaining_orders else Decimal('0')

        # Re-evaluate rank
        logic.check_and_update_rank(member, db)

        # 2. Roll back upline leg volumes & re-evaluate ranks
        curr = member
        while curr and curr.parent_id:
            parent = db.query(models.Member).filter(models.Member.id == curr.parent_id).first()
            if not parent:
                break
            if curr.position == 'LEFT':
                parent.left_leg_volume = max(Decimal('0'), (parent.left_leg_volume or Decimal('0')) - purchase_amount)
            else:
                parent.right_leg_volume = max(Decimal('0'), (parent.right_leg_volume or Decimal('0')) - purchase_amount)
            logic.check_and_update_rank(parent, db)
            curr = parent

        # 3. Reverse all positive transactions
        original_txs = db.query(models.Transaction).filter(
            models.Transaction.order_id == order.id,
            models.Transaction.amount > 0,
            ~models.Transaction.tx_type.like('%_REVERSAL')
        ).all()

        reversal_types = {
            'DAILY_DIVIDEND', 'COMMISSION', 'RANK_BONUS',
            'CENTER_BONUS', 'BRANCH_BONUS', 'COIN_AIRDROP', 'PURCHASE'
        }

        reversed_count = 0
        for tx in original_txs:
            if tx.tx_type not in reversal_types:
                continue

            recipient = db.query(models.Member).filter(models.Member.id == tx.member_id).first()
            if not recipient:
                continue

            if tx.tx_type == 'COIN_AIRDROP':
                recipient.telox_coins = max(Decimal('0'), (recipient.telox_coins or Decimal('0')) - tx.amount)
                db.add(models.Transaction(
                    member_id=recipient.id,
                    order_id=order.id,
                    tx_type='COIN_AIRDROP_REVERSAL',
                    amount=-tx.amount,
                    currency='COIN',
                    description=f'[ORDER CANCELLED] Coin airdrop reversed — Order #{ORDER_ID[:8]}'
                ))
            elif tx.tx_type == 'PURCHASE':
                db.add(models.Transaction(
                    member_id=recipient.id,
                    order_id=order.id,
                    tx_type='PURCHASE_REVERSAL',
                    amount=-tx.amount,
                    currency='USD',
                    description=f'[ORDER CANCELLED] Purchase reversed — Order #{ORDER_ID[:8]}'
                ))
            else:
                # Cash payout types
                recipient.cash_wallet = (recipient.cash_wallet or Decimal('0')) - tx.amount
                recipient.accumulated_income = (recipient.accumulated_income or Decimal('0')) - tx.amount
                recipient.current_cycle_income = max(Decimal('0.00'), (recipient.current_cycle_income or Decimal('0')) - tx.amount)
                db.add(models.Transaction(
                    member_id=recipient.id,
                    order_id=order.id,
                    tx_type=f'{tx.tx_type}_REVERSAL',
                    amount=-tx.amount,
                    currency='USD',
                    description=f'[ORDER CANCELLED] {tx.tx_type} reversed — Order #{ORDER_ID[:8]} | Original: {tx.description}'
                ))
            reversed_count += 1

        # 4. Record ORDER_CANCELLED transaction for the member
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order.id,
            tx_type='ORDER_CANCELLED',
            amount=Decimal('0'),
            currency='USD',
            description=f'Order #{ORDER_ID[:8]} cancelled — ${purchase_amount} purchase reversed'
        ))

        db.commit()

        # Refresh to get updated values
        db.refresh(member)
        db.refresh(order)

        print("\n" + "="*80)
        print("AFTER CANCELLATION")
        print("="*80)
        print(f"  Order:                  {ORDER_ID[:8]} | ${order.total_amount} | {order.status}")
        print(f"  Member:                 {member.email}")
        print(f"  accumulated_sales:      ${member.accumulated_sales}")
        print(f"  current_cycle_sales:    ${member.current_cycle_sales}")
        print(f"  current_cycle_income:   ${member.current_cycle_income}")
        print(f"  highest_purchase:       ${member.highest_purchase}")
        print(f"  cash_wallet:            ${member.cash_wallet}")
        print(f"  telox_coins:            {member.telox_coins}")
        print(f"  rank:                   {member.rank}")
        print(f"\n  Reversed {reversed_count} transactions")
        print("\n  ORDER CANCELLED SUCCESSFULLY!")

    except Exception as e:
        db.rollback()
        print(f"ERROR: {e}")
        import traceback; traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    run()
