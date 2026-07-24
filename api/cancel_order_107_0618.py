"""
Cancel the $3000 order for ajfarmllc107@gmail.com placed on 6/18/2026 (PT).
Order ID: b1342e41-560f-4607-9d3c-d100ea97b9b1

This script uses the same reversal logic as the admin order cancellation endpoint
in main.py (lines 1418-1563) to ensure consistency.

Steps:
1. Snapshot the member's current state (for audit)
2. Mark the order as CANCELLED
3. Roll back purchaser's accumulated_sales, current_cycle_sales & highest_purchase
4. Roll back upline leg volumes & re-evaluate ranks
5. Reverse ALL distributions (commissions, dividends, rank bonuses, etc.)
6. Log everything for audit trail
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from decimal import Decimal
from database import SessionLocal
import models
import telox_logic as logic

ORDER_ID = 'b1342e41-560f-4607-9d3c-d100ea97b9b1'
MEMBER_EMAIL = 'ajfarmllc107@gmail.com'
ADMIN_EMAIL = 'branfordross@gmail.com'

def main():
    db = SessionLocal()
    try:
        # Load the order
        order = db.query(models.Order).filter(models.Order.id == ORDER_ID).first()
        if not order:
            print(f"ERROR: Order {ORDER_ID} not found!")
            return
        
        if order.status == 'CANCELLED':
            print(f"Order {ORDER_ID} is already CANCELLED. Aborting.")
            return
        
        member = db.query(models.Member).filter(models.Member.id == order.member_id).first()
        admin = db.query(models.Member).filter(models.Member.email == ADMIN_EMAIL).first()
        
        if not member or member.email != MEMBER_EMAIL:
            print(f"ERROR: Order member mismatch! Expected {MEMBER_EMAIL}, got {member.email if member else 'None'}")
            return
        
        purchase_amount = Decimal(str(order.total_amount))
        
        print("=" * 70)
        print(f"CANCELLATION: Order {ORDER_ID}")
        print(f"Member: {member.email} ({member.full_name})")
        print(f"Amount: ${purchase_amount}")
        print(f"Order Date (UTC): {order.created_at}")
        print(f"Current Status: {order.status}")
        print("=" * 70)
        
        # Snapshot BEFORE
        print(f"\n--- BEFORE State ---")
        print(f"  cash_wallet:        ${member.cash_wallet}")
        print(f"  accumulated_income: ${member.accumulated_income}")
        print(f"  accumulated_sales:  ${member.accumulated_sales}")
        print(f"  current_cycle_income: ${member.current_cycle_income}")
        print(f"  current_cycle_sales:  ${member.current_cycle_sales}")
        print(f"  highest_purchase:   ${member.highest_purchase}")
        print(f"  rank:               {member.rank}")
        print(f"  left_leg_volume:    ${member.left_leg_volume}")
        print(f"  right_leg_volume:   ${member.right_leg_volume}")
        print(f"  telox_coins:        {member.telox_coins}")
        
        # Count original transactions
        original_txs = db.query(models.Transaction).filter(
            models.Transaction.order_id == ORDER_ID,
            models.Transaction.amount > 0,
            ~models.Transaction.tx_type.like('%_REVERSAL')
        ).all()
        
        reversal_types = {
            'DAILY_DIVIDEND', 'COMMISSION', 'RANK_BONUS',
            'CENTER_BONUS', 'BRANCH_BONUS', 'COIN_AIRDROP', 'PURCHASE'
        }
        
        # Summary of what will be reversed
        tx_summary = {}
        total_cash_to_reverse = Decimal('0')
        for tx in original_txs:
            if tx.tx_type not in reversal_types:
                continue
            key = tx.tx_type
            if key not in tx_summary:
                tx_summary[key] = {'count': 0, 'total': Decimal('0')}
            tx_summary[key]['count'] += 1
            tx_summary[key]['total'] += tx.amount
            if tx.tx_type not in ('COIN_AIRDROP', 'PURCHASE'):
                total_cash_to_reverse += tx.amount
        
        print(f"\n--- Transactions to Reverse ---")
        for tx_type, info in sorted(tx_summary.items()):
            print(f"  {tx_type}: {info['count']} transactions, total ${info['total']}")
        print(f"  TOTAL CASH TO REVERSE: ${total_cash_to_reverse}")
        
        # Count distinct members affected
        member_ids = set(tx.member_id for tx in original_txs if tx.tx_type in reversal_types)
        print(f"  Distinct members affected: {len(member_ids)}")
        
        # ── START CANCELLATION ──────────────────────────────────────────────
        print(f"\n>>> Processing cancellation...")
        
        # 1. Mark order as CANCELLED
        old_status = order.status
        order.status = 'CANCELLED'
        
        # 2. Roll back purchaser's accumulated_sales, current_cycle_sales & highest_purchase
        member.accumulated_sales = max(Decimal('0'), (member.accumulated_sales or Decimal('0')) - purchase_amount)
        member.current_cycle_sales = max(Decimal('0'), (member.current_cycle_sales or Decimal('0')) - purchase_amount)
        
        # Re-evaluate highest_purchase
        remaining_orders = db.query(models.Order).filter(
            models.Order.member_id == member.id,
            models.Order.status == 'COMPLETED',
            models.Order.id != ORDER_ID
        ).order_by(models.Order.total_amount.desc()).first()
        member.highest_purchase = Decimal(str(remaining_orders.total_amount)) if remaining_orders else Decimal('0')
        
        # Re-evaluate purchaser's own rank
        logic.check_and_update_rank(member, db)
        
        # 3. Roll back upline leg volumes & re-evaluate ranks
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
        
        # 4. Reverse ALL original positive-payout transactions
        reversal_count = 0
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
                    order_id=ORDER_ID,
                    tx_type='COIN_AIRDROP_REVERSAL',
                    amount=-tx.amount,
                    currency='COIN',
                    description=f'[ORDER CANCELLED] Coin airdrop reversed — Order #{ORDER_ID[:8]}'
                ))
            elif tx.tx_type == 'PURCHASE':
                db.add(models.Transaction(
                    member_id=recipient.id,
                    order_id=ORDER_ID,
                    tx_type='PURCHASE_REVERSAL',
                    amount=-tx.amount,
                    currency='USD',
                    description=f'[ORDER CANCELLED] Purchase reversed — Order #{ORDER_ID[:8]}'
                ))
            else:
                # Cash payout types: deduct from recipient wallet & income counters
                recipient.cash_wallet = (recipient.cash_wallet or Decimal('0')) - tx.amount
                recipient.accumulated_income = (recipient.accumulated_income or Decimal('0')) - tx.amount
                recipient.current_cycle_income = max(Decimal('0.00'), (recipient.current_cycle_income or Decimal('0')) - tx.amount)
                db.add(models.Transaction(
                    member_id=recipient.id,
                    order_id=ORDER_ID,
                    tx_type=f'{tx.tx_type}_REVERSAL',
                    amount=-tx.amount,
                    currency='USD',
                    description=f'[ORDER CANCELLED] {tx.tx_type} reversed — Order #{ORDER_ID[:8]} | Original: {tx.description}'
                ))
            
            reversal_count += 1
        
        # 5. Non-wallet order — log the cancellation
        wallet_purchase_tx = db.query(models.Transaction).filter(
            models.Transaction.order_id == ORDER_ID,
            models.Transaction.tx_type == 'WALLET_PURCHASE'
        ).first()
        
        if wallet_purchase_tx:
            agent_fee_tx = db.query(models.Transaction).filter(
                models.Transaction.order_id == ORDER_ID,
                models.Transaction.tx_type == 'AGENT_FEE'
            ).first()
            cashout_tx = db.query(models.Transaction).filter(
                models.Transaction.order_id == ORDER_ID,
                models.Transaction.tx_type == 'CASHOUT_COMMISSION'
            ).first()
            total_deducted = abs(wallet_purchase_tx.amount)
            if agent_fee_tx:
                total_deducted += abs(agent_fee_tx.amount)
            if cashout_tx:
                total_deducted += abs(cashout_tx.amount)
            member.cash_wallet = (member.cash_wallet or Decimal('0')) + total_deducted
            db.add(models.Transaction(
                member_id=member.id,
                order_id=ORDER_ID,
                tx_type='WALLET_REFUND',
                amount=total_deducted,
                currency='USD',
                description=f'[ORDER CANCELLED] Wallet refund for Order #{ORDER_ID[:8]} — ${total_deducted:.2f} returned'
            ))
            print(f"  Wallet purchase detected — refunding ${total_deducted:.2f}")
        else:
            db.add(models.Transaction(
                member_id=member.id,
                order_id=ORDER_ID,
                tx_type='ORDER_CANCELLED',
                amount=-purchase_amount,
                currency='USD',
                description=f'[ORDER CANCELLED] Order #{ORDER_ID[:8]} — ${purchase_amount:.2f} voided by admin'
            ))
        
        # 6. Notify the purchaser
        db.add(models.Notification(
            member_id=member.id,
            title='Order Cancelled',
            content=(
                f'Your order #{ORDER_ID[:8]} for ${purchase_amount:.2f} has been cancelled by the admin. '
                f'All associated commissions, bonuses, and dividends have been reversed.'
            )
        ))
        
        # 7. Admin log
        db.add(models.AdminLog(
            admin_id=admin.id if admin else member.id,
            target_type='ORDER',
            target_id=str(ORDER_ID),
            action='UPDATE_STATUS',
            old_value=old_status,
            new_value='CANCELLED'
        ))
        
        print(f"  Reversed {reversal_count} transactions")
        
        # Refresh member state
        db.flush()
        db.refresh(member)
        
        print(f"\n--- AFTER State ---")
        print(f"  cash_wallet:        ${member.cash_wallet}")
        print(f"  accumulated_income: ${member.accumulated_income}")
        print(f"  accumulated_sales:  ${member.accumulated_sales}")
        print(f"  current_cycle_income: ${member.current_cycle_income}")
        print(f"  current_cycle_sales:  ${member.current_cycle_sales}")
        print(f"  highest_purchase:   ${member.highest_purchase}")
        print(f"  rank:               {member.rank}")
        print(f"  left_leg_volume:    ${member.left_leg_volume}")
        print(f"  right_leg_volume:   ${member.right_leg_volume}")
        print(f"  telox_coins:        {member.telox_coins}")
        
        # COMMIT
        db.commit()
        print(f"\n✅ COMMITTED. Order {ORDER_ID} is now CANCELLED.")
        print(f"   All {reversal_count} distribution transactions have been reversed.")
        
    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    main()
