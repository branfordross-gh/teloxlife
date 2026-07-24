import os
import sys
from datetime import datetime, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session
from decimal import Decimal

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import database, models, telox_logic as logic

def distribute_daily_dividends_for_purchase(member, order_amount, db, order_id=None):
    """
    Distributes daily bonus immediately upon purchase completion.
    Formula: (30% of Order Amount) * (Member Units / (Total System Units + 100))
    """
    if order_id:
        # Check for existing DAILY_BONUS for this order_id
        existing = db.query(models.Transaction).filter(
            models.Transaction.member_id == member.id,
            models.Transaction.tx_type == 'DAILY_BONUS',
            models.Transaction.order_id == order_id
        ).first()
        if existing:
            return

    # 1. Pool is 30% of the sale amount
    pool_amount = float(order_amount) * 0.30

    # 2. Get total system units (sum of floored units for all members) + 100 baseline
    system_units_calc = db.query(func.sum(func.floor(models.Member.accumulated_sales / 500))).scalar() or 0
    total_system_units = float(int(system_units_calc) + 100)

    # 3. Get member's units (floored at $500)
    member_units = float(int(float(member.accumulated_sales) // 500))

    if member_units > 0:
        proportion = member_units / total_system_units
        payout = pool_amount * proportion

        if payout > 0:
            formula = f"({pool_amount:.2f} * {int(member_units)}/{int(total_system_units)})"
            # Use telox_logic.apply_payout_with_rotation to enforce Income Caps
            logic.apply_payout_with_rotation(member, payout, db, 'DAILY_BONUS', f'Daily Bonus (Potential) | Calculation: {formula}', order=db.query(models.Order).filter(models.Order.id == order_id).first() if order_id else None)

    db.commit()
