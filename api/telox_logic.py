from sqlalchemy.orm import Session
import models, crud
from decimal import Decimal
from sqlalchemy import func
import traceback
from datetime import datetime, timedelta

# --- Constants ---
# No house management fee — full purchase amount = net volume

# --- Distribution from Purchase Amount ---
DAILY_DIVIDEND_RATE = Decimal('0.30')   # 30% of purchase amount → Daily Dividend pool
CENTER_BONUS_RATE = Decimal('0.03')     # 3% of purchase amount → Center head
BRANCH_BONUS_RATE = Decimal('0.02')     # 2% of purchase amount → Branch head

# --- Paid from House Account (NOT deducted from purchase amount) ---
COMMISSION_RATE = Decimal('0.10')       # 10% of purchase amount → Sponsor (from House)
# Rank bonuses are also from House account (not purchase deduction)
# If member has no sponsor, commission is not distributed.

RANK_REQUIREMENTS = {
    '1 Star': {'total': 50000.0, 'bonus': 0.07, 'cap': 2.0},
    '2 Star': {'total': 100000.0, 'bonus': 0.05, 'cap': 2.0},
    '3 Star': {'total': 250000.0, 'bonus': 0.04, 'cap': 2.0},
    'Director': {'total': 500000.0, 'bonus': 0.07, 'cap': 3.0},
    'Master': {'total': 25000000.0, 'bonus': 0.04, 'cap': 3.0},
    'Globalist': {'total': 100000000.0, 'bonus': 0.03, 'cap': 3.0}
}

# --- Bonus Earning Progress Threshold for Rank Retention ---
# High rankers must maintain a minimum remaining earning capacity
# (max_income - current_cycle_income) to keep their rank.
RANK_RETENTION_REMAINING = {
    '1 Star': 3300.0,
    '2 Star': 3300.0,
    '3 Star': 3300.0,
    'Director': 11000.0,
    'Master': 11000.0,
    'Globalist': 11000.0
}

# --- Minimum Qualifying Purchases for Rank Retention ---
# High rankers must have at least this much in current_cycle_sales
# to keep their rank (shown as "Qualifying Purchases (Total)" on Dashboard).
RANK_RETENTION_MIN_SALES = {
    '1 Star': 3000.0,
    '2 Star': 3000.0,
    '3 Star': 3000.0,
    'Director': 10000.0,
    'Master': 10000.0,
    'Globalist': 10000.0
}

# --- Coin Airdrop Tiers ---
# At each purchase >= $500, airdrop a percentage of purchase amount as TeloX Coins
COIN_AIRDROP_TIERS = [
    (Decimal('100000'), Decimal('0.35')),   # $100,000+ → 35%
    (Decimal('50000'),  Decimal('0.30')),    # $50,000–$99,999 → 30%
    (Decimal('30000'),  Decimal('0.25')),    # $30,000–$49,999 → 25%
    (Decimal('3000'),   Decimal('0.20')),    # $3,000–$29,999 → 20%
    (Decimal('500'),    Decimal('0.10')),    # $500–$2,999 → 10%
]

# --- Utility Functions ---

def is_in_probation(member: models.Member, db: Session) -> bool:
    """
    Checks if a member is in the 14-day probation period.
    Probation starts from the date of the first purchase >= $500.
    Admins are exempt from probation.
    """
    if member.is_admin:
        return False

    # Find the earliest COMPLETED order
    first_purchase = db.query(models.Order).filter(
        models.Order.member_id == member.id,
        models.Order.status == 'COMPLETED'
    ).order_by(models.Order.created_at.asc()).first()

    if not first_purchase:
        return False # No purchase yet, so not in probation (can't payout anyway with 0 balance)

    probation_end_date = first_purchase.created_at + timedelta(days=14)
    return datetime.now(first_purchase.created_at.tzinfo) < probation_end_date

def get_total_system_units(db: Session):
    """1 Unit = $500 accumulated sales. Sum of units across all members."""
    members = db.query(models.Member).all()
    total_units = 0
    for m in members:
        units = int(float(m.accumulated_sales) // 500)
        total_units += units
    return max(total_units, 1)

def _calc_leg_volumes(member_id, db):
    """Dynamically sum accumulated_sales of all descendants for each leg from the current tree."""
    children = db.query(models.Member).filter(models.Member.parent_id == member_id).all()
    left = 0.0
    right = 0.0
    for c in children:
        # Total for this child = its own accumulated_sales + all descendants
        total = float(c.accumulated_sales or 0)
        stack = [c.id]
        while stack:
            kids = db.query(models.Member).filter(models.Member.parent_id == stack.pop()).all()
            for k in kids:
                total += float(k.accumulated_sales or 0)
                stack.append(k.id)
        if c.position == 'LEFT':
            left += total
        else:
            right += total
    return left, right

def check_and_update_rank(member: models.Member, db: Session):
    """Determine the rank based on the member's current cycle sales and downline volume.

    Rules (per admin spec):
    - 1 Star: current_cycle_sales >= $3,000 + downline total (excluding self) >= $50,000 + 5+ direct sponsors
              (NO leg balancing required for 1 Star)
    - 2 Star: current_cycle_sales >= $3,000 + downline total >= $100,000 + leg balancing + 5+ direct sponsors
    - 3 Star: current_cycle_sales >= $3,000 + downline total >= $250,000 + leg balancing + 5+ direct sponsors
    - Director: current_cycle_sales >= $10,000 + downline total >= $500,000 + leg balancing + 7+ direct sponsors
    - Master, Globalist: same rules with higher downline requirements
    """
    current_cycle_sales = float(member.current_cycle_sales or 0)
    left_leg, right_leg = _calc_leg_volumes(member.id, db)

    # Count direct sponsors with real purchase activity.
    # Empty/new accounts (sponsored but no purchase >= $500) do NOT count toward rank qualification.
    direct_sponsor_count = db.query(models.Member).filter(
        models.Member.sponsor_id == member.id,
        models.Member.highest_purchase >= 500
    ).count()

    # Minimum self-purchase requirement: must have >= $500 to qualify for any rank
    if float(member.highest_purchase) < 500:
        if member.rank != 'General':
            member.rank = 'General'
        return 'General'

    # Downline total = left + right leg volumes ONLY.
    # Self purchases (personal sales) are EXCLUDED from downline volume per business rule.
    downline_total = left_leg + right_leg

    new_rank = 'General'
    # Iterate from highest to lowest rank
    for rank_name, reqs in sorted(RANK_REQUIREMENTS.items(), key=lambda x: x[1]['total'], reverse=True):
        req_volume = reqs['total']

        if rank_name in ('Director', 'Master', 'Globalist'):
            # Director and higher: cycle_sales >= $10,000 + 7+ sponsors + leg balancing
            if direct_sponsor_count < 7:
                continue
            if current_cycle_sales < 10000:
                continue
            # Leg balancing required for Director+
            cond1 = downline_total >= req_volume
            cond2 = min(left_leg, right_leg) >= (0.3 * req_volume)
            cond3 = max(left_leg, right_leg) >= (0.7 * req_volume)
            if cond1 and cond2 and cond3:
                new_rank = rank_name
                break
        elif rank_name == '1 Star':
            # 1 Star: cycle_sales >= $3,000 + 5+ sponsors + downline total >= $50,000
            # NO leg balancing required for 1 Star (per admin spec)
            if direct_sponsor_count < 5:
                continue
            if current_cycle_sales < 3000:
                continue
            if downline_total >= req_volume:
                new_rank = rank_name
                break
        else:
            # 2 Star, 3 Star: cycle_sales >= $3,000 + 5+ sponsors + leg balancing
            if direct_sponsor_count < 5:
                continue
            if current_cycle_sales < 3000:
                continue
            cond1 = downline_total >= req_volume
            cond2 = min(left_leg, right_leg) >= (0.3 * req_volume)
            cond3 = max(left_leg, right_leg) >= (0.7 * req_volume)
            if cond1 and cond2 and cond3:
                new_rank = rank_name
                break

    if member.rank != new_rank:
        old_rank = member.rank
        member.rank = new_rank
        # Log rank promotion
        if new_rank != 'General':
            db.add(models.Transaction(
                member_id=member.id,
                tx_type='RANK_PROMOTION',
                amount=Decimal('0'),
                description=f'Promoted to {new_rank}! Cumulative cycle sales: ${current_cycle_sales:.2f}, Downline total: ${downline_total:.2f}.'
            ))
            try:
                db.add(models.Notification(
                    member_id=member.id,
                    title=f'Rank Promoted to {new_rank}!',
                    content=f'Congratulations! You have been promoted to {new_rank}! Current cycle sales: ${current_cycle_sales:.2f}, Downline total: ${downline_total:.2f}.'
                ))
            except Exception:
                pass
    return new_rank

def check_rank_retention_downgrade(member: models.Member, db: Session):
    if member.rank == 'General':
        return False
    retention_remaining = RANK_RETENTION_REMAINING.get(member.rank)
    min_sales = RANK_RETENTION_MIN_SALES.get(member.rank)
    if retention_remaining is None or min_sales is None:
        return False

    rank_info = RANK_REQUIREMENTS.get(member.rank)
    cycle_sales = float(member.current_cycle_sales or 0)
    accum_sales = float(member.accumulated_sales or 0)
    current_cycle = float(member.current_cycle_income or 0)

    cap_multiplier = 2.0
    if rank_info:
        cap_multiplier = rank_info['cap']
    elif accum_sales < 3000:
        cap_multiplier = 0.64

    max_income = cycle_sales * cap_multiplier
    remaining = max_income - current_cycle

    downgrade_reason = None
    if cycle_sales < min_sales:
        downgrade_reason = f'Qualifying Purchases ${cycle_sales:.2f} below ${float(min_sales):.2f} minimum'
    elif remaining < retention_remaining:
        downgrade_reason = f'Remaining earning capacity ${remaining:.2f} below ${float(retention_remaining):.2f}'

    if downgrade_reason is None:
        return False

    old_rank = member.rank
    new_rank = '3 Star' if member.rank in ('Director', 'Master', 'Globalist') else 'General'
    member.rank = new_rank
    import logging
    logging.warning(f'Rank downgraded: {member.email} from {old_rank} to {new_rank} ({downgrade_reason})')
    db.add(models.Transaction(
        member_id=member.id,
        tx_type='RANK_DOWNGRADE',
        amount=Decimal('0'),
        description=f'Rank downgraded from {old_rank} to {new_rank} — {downgrade_reason}'
    ))
    db.add(models.Notification(
        member_id=member.id,
        title='Rank Downgraded',
        content=f'Your rank has been downgraded from {old_rank} to {new_rank}. {downgrade_reason}. Repurchase to restore your rank.'
    ))
    for admin_email in ['admin@intellibourne.com', 'branfordross@gmail.com', 'usazeus1@gmail.com', 'admin@teloxlife.com']:
        admin = db.query(models.Member).filter(models.Member.email == admin_email).first()
        if admin:
            db.add(models.Notification(
                member_id=admin.id,
                title=f'Rank Downgrade: {member.full_name or member.email}',
                content=f'{member.full_name or member.email} ({member.telox_id}) was downgraded from {old_rank} to {new_rank}. {downgrade_reason}.'
            ))
    return True

def apply_payout(member: models.Member, amount: Decimal, tx_type: str, description: str, db: Session, order_id=None):
    if amount <= 0: return

    # Frozen members do not receive any income
    if member.is_frozen:
        return

    # Network owner exemption — no income cap applied
    if member.email == 'usazeus1@gmail.com':
        member.cash_wallet += amount
        member.accumulated_income += amount
        member.current_cycle_income = (member.current_cycle_income or Decimal('0')) + amount
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order_id,
            tx_type=tx_type,
            amount=amount,
            description=description
        ))
        return

    # Business rule: Members with < $500 self-purchase do not receive any incentives
    # EXCEPT for Sponsoring Commission ('COMMISSION'), which only requires >= $100 self-purchase.
    # Members with < $100 self-purchase receive absolutely nothing.
    highest_pur = float(member.highest_purchase or 0)
    if tx_type == 'COMMISSION':
        if highest_pur < 100:
            return
    else:
        if highest_pur < 500:
            return

    rank_info = RANK_REQUIREMENTS.get(member.rank)
    # Cap rule (matches member Dashboard "Self Purchase Cap Qualification"):
    #   High rankers (Star/Director/Master/Globalist) keep their rank payout
    #   limit (200% Stars, 300% Director+) until cycle income hits it.
    #   General members only: cycle purchases < $3,000 → 64%, else → 200%.
    accum_sales = member.accumulated_sales or Decimal('0')
    cycle_sales = member.current_cycle_sales or Decimal('0')

    if rank_info:
        cap_multiplier = Decimal(str(rank_info['cap']))
    elif cycle_sales < Decimal('3000'):
        cap_multiplier = Decimal('0.64')
    else:
        cap_multiplier = Decimal('2.0')  # General rank: 200% when cycle purchases >= $3,000

    max_income = cycle_sales * cap_multiplier
    current_cycle = member.current_cycle_income or Decimal('0')

    actual_payout = amount
    is_capped = False
    just_reached_cap = False

    # Sponsoring Commission ('COMMISSION') is exempt from cap calculations ONLY for members with < $3,000 personal purchases.
    # Members with >= $3,000 personal purchases are subject to the cap and allocate commission to their cycle cap.
    is_commission_exempt = (tx_type == 'COMMISSION' and accum_sales < Decimal('3000'))

    if not is_commission_exempt and cycle_sales > 0:
        if current_cycle >= max_income:
            actual_payout = Decimal('0')
            is_capped = True
        elif current_cycle + amount > max_income:
            actual_payout = max_income - current_cycle
            is_capped = True
            just_reached_cap = True
        elif current_cycle + amount == max_income:
            is_capped = True
            just_reached_cap = True

    if actual_payout > 0:
        member.cash_wallet += actual_payout
        member.accumulated_income += actual_payout
        if not is_commission_exempt:
            member.current_cycle_income += actual_payout

        db.add(models.Transaction(
            member_id=member.id,
            order_id=order_id,
            tx_type=tx_type,
            amount=actual_payout,
            description=description + (f" (Capped at {int(cap_multiplier*100)}%)" if is_capped else "")
        ))
    elif is_capped:
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order_id,
            tx_type=tx_type,
            amount=Decimal('0'),
            description=description + f" (SKIPPED: Cap of {int(cap_multiplier*100)}% reached)"
        ))

    if just_reached_cap:
        # Record cap reached transaction
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order_id,
            tx_type='EARNING_CAP_REACHED',
            amount=Decimal('0.00'),
            description=f"Earning cap of ${max_income:.2f} reached ({int(cap_multiplier*100)}% of cycle sales)."
        ))
        # Record notification
        db.add(models.Notification(
            member_id=member.id,
            title="Earning Cap Reached / 수익 캡 도달",
            content=f"You have reached your earning cap of ${max_income:.2f} ({int(cap_multiplier*100)}% of your cycle purchases). Please purchase $500 or more to renew your earning cycle and resume receiving bonuses."
        ))

def get_coin_airdrop_rate(purchase_amount: Decimal) -> Decimal:
    """
    Determine the coin airdrop percentage based on purchase amount.
    Returns the rate (e.g. 0.10 for 10%) or 0 if below $500.
    """
    for threshold, rate in COIN_AIRDROP_TIERS:
        if purchase_amount >= threshold:
            return rate
    return Decimal('0')

def process_purchase(member: models.Member, total_cash: float, db: Session, order: models.Order = None):
    try:
        purchase_amount = Decimal(str(total_cash))

        # No house fee deduction — full purchase amount is the volume
        order_id = order.id if order else None

        member.accumulated_sales += purchase_amount
        
        # Update rank BEFORE cap calculation so new rank's cap is used
        check_and_update_rank(member, db)
        
        personal_purchase = member.current_cycle_sales or Decimal('0.00')
        if personal_purchase > 0:
            accum_sales_before = (member.accumulated_sales or Decimal('0.00')) - purchase_amount
            highest_purchase_before = member.highest_purchase or Decimal('0.00')

            rank_info = RANK_REQUIREMENTS.get(member.rank)
            if rank_info:
                cap_multiplier = Decimal(str(rank_info['cap']))
            elif accum_sales_before < Decimal('3000'):
                cap_multiplier = Decimal('0.64')
            else:
                cap_multiplier = Decimal('2.0')
            
            max_income = personal_purchase * cap_multiplier
            current_cycle_income = member.current_cycle_income or Decimal('0.00')
            
            if current_cycle_income >= max_income:
                # Capped! Renewal purchase: reset cycle sales and cycle income
                member.current_cycle_sales = purchase_amount
                member.current_cycle_income = Decimal('0.00')
                
                # Log CYCLE_RESET transaction
                db.add(models.Transaction(
                    member_id=member.id,
                    order_id=order_id,
                    tx_type='CYCLE_RESET',
                    amount=Decimal('0.00'),
                    description=f"Earning cycle renewed with new purchase of ${purchase_amount:.2f} (Previous cycle sales: ${personal_purchase:.2f}, capped at ${max_income:.2f})."
                ))
                # Log Notification
                db.add(models.Notification(
                    member_id=member.id,
                    title="Earning Cycle Renewed / 수익 사이클 갱신 완료",
                    content=f"Your earning cycle has been successfully renewed with a new purchase of ${purchase_amount:.2f}."
                ))
            else:
                # Upgrade: add to current cycle sales
                member.current_cycle_sales = personal_purchase + purchase_amount
        else:
            # Initial purchase
            member.current_cycle_sales = purchase_amount
            member.current_cycle_income = Decimal('0.00')

        if purchase_amount > (member.highest_purchase or 0):
            member.highest_purchase = purchase_amount


        # --- Update upline leg volumes & rank ---
        curr = member
        while curr and curr.parent_id:
            parent = crud.get_member_by_id(db, curr.parent_id)
            if not parent: break
            if curr.position == 'LEFT':
                parent.left_leg_volume += purchase_amount
            else:
                parent.right_leg_volume += purchase_amount
            check_and_update_rank(parent, db)
            curr = parent

        # ====================================================================
        # DISTRIBUTIONS FROM PURCHASE AMOUNT
        # (These are funded by the purchase itself)
        # ====================================================================

        # --- 1) Daily Dividend (30%) → All OTHER members, unit-based ---
        # 1 unit = $500 accumulated sales (floor). Members with < $500 get 0 units.
        # Purchaser is EXCLUDED from receiving their own purchase's dividend.
        dividend_pool = purchase_amount * DAILY_DIVIDEND_RATE

        # Get all members EXCEPT the purchaser, with accumulated_sales >= 500
        other_members = db.query(models.Member).filter(
            models.Member.id != member.id,
            models.Member.accumulated_sales >= 500
        ).all()

        # Calculate total units of all other qualifying members
        total_other_units = 0
        member_units_map = {}
        for m in other_members:
            m_sales = float(m.accumulated_sales or 0)
            units = int(m_sales // 500)
            if units > 0:
                member_units_map[m.id] = units
                total_other_units += units

        if total_other_units > 0:
            for m in other_members:
                m_units = member_units_map.get(m.id, 0)
                if m_units == 0:
                    continue
                member_share = dividend_pool * Decimal(str(m_units)) / Decimal(str(total_other_units))
                if member_share > 0:
                    share_pct = (m_units / total_other_units * 100)
                    m_sales = float(m.accumulated_sales or 0)
                    apply_payout(m, member_share, 'DAILY_DIVIDEND',
                                 f'Daily Bonus: ${member_share:.2f} | '
                                 f'Pool ${dividend_pool:.2f} (30% of ${purchase_amount:.2f}) × '
                                 f'Your units {m_units} (${m_sales:.0f}/500) / '
                                 f'Total units {total_other_units} ({share_pct:.1f}%) | '
                                 f'From {member.email} purchase ${purchase_amount:.2f}',
                                 db, order_id)

        # --- 2) Center Bonus (3%) ---
        if member.center:
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(member.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_bonus = purchase_amount * CENTER_BONUS_RATE
                apply_payout(center_head, center_bonus, 'CENTER_BONUS',
                             f'Center Bonus (3%): ${center_bonus:.2f} from {member.email} | Purchase ${purchase_amount:.2f}',
                             db, order_id)

        # --- 3) Branch Bonus (2%) ---
        if member.branch:
            branch_head = db.query(models.Member).filter(
                func.lower(models.Member.branch) == func.lower(member.branch),
                models.Member.is_branch_role == True
            ).first()
            if branch_head:
                branch_bonus = purchase_amount * BRANCH_BONUS_RATE
                apply_payout(branch_head, branch_bonus, 'BRANCH_BONUS',
                             f'Branch Bonus (2%): ${branch_bonus:.2f} from {member.email} | Purchase ${purchase_amount:.2f}',
                             db, order_id)

        # --- 4) TeloX Coin Airdrop (tiered by purchase amount) ---
        airdrop_rate = get_coin_airdrop_rate(purchase_amount)
        if airdrop_rate > 0:
            coins_to_airdrop = purchase_amount * airdrop_rate
            airdrop_pct = int(airdrop_rate * 100)

            member.telox_coins += coins_to_airdrop

            db.add(models.Transaction(
                member_id=member.id,
                order_id=order_id,
                tx_type='COIN_AIRDROP',
                amount=coins_to_airdrop,
                currency='COIN',
                description=f'TeloX Coin Airdrop ({airdrop_pct}%): {coins_to_airdrop:.2f} coins | Purchase ${purchase_amount:.2f}'
            ))

        # ====================================================================
        # BONUSES FROM HOUSE ACCOUNT
        # (These are company costs — NOT deducted from the purchase amount)
        # ====================================================================

        # --- 5) 10% Sponsoring Commission → Sponsor (추천 수당) [FROM HOUSE] ---
        # Only distributed if the member has a designated sponsor (invitor).
        # If no sponsor exists, commission is not distributed.
        if member.sponsor_id:
            sponsor = crud.get_member_by_id(db, member.sponsor_id)
            if sponsor:
                spons_comm = purchase_amount * COMMISSION_RATE
                apply_payout(sponsor, spons_comm, 'COMMISSION',
                             f'Sponsoring Commission (10%) [House Account]: ${spons_comm:.2f} from {member.email} | Purchase ${purchase_amount:.2f}',
                             db, order_id)

        # --- 6) Rank Bonuses (System-wide sharing among same rankers) [FROM HOUSE] ---
        # Paid from House account. For each rank (1 Star ~ Globalist), the rank's pool (e.g. 7% for 1 Star)
        # is divided equally among all members currently holding that rank.
        # If no member holds the rank, the pool goes to the TeloX gross profit wallet (usazeus1@gmail.com)
        # marked as "Unallocated Ranker Bonus".
        for rank_name, reqs in RANK_REQUIREMENTS.items():
            bonus_rate = Decimal(str(reqs['bonus']))
            rank_pool = purchase_amount * bonus_rate
            
            # Query all qualified members who currently hold this rank
            rank_members = db.query(models.Member).filter(models.Member.rank == rank_name).all()
            num_rankers = len(rank_members)
            
            if num_rankers > 0:
                share_amount = rank_pool / Decimal(str(num_rankers))
                rank_pct = int(bonus_rate * 100)
                for r_member in rank_members:
                    apply_payout(r_member, share_amount, 'RANK_BONUS',
                                 f'{rank_name} Rank Bonus Shared: ${share_amount:.2f} (Pool ${rank_pool:.2f} [{rank_pct}% of ${purchase_amount:.2f}] shared among {num_rankers} rankers) | From {member.email} purchase',
                                 db, order_id)
            else:
                # No rankers exist for this rank, allocate pool to TeloX branch head (usazeus1@gmail.com)
                branch_head = db.query(models.Member).filter(models.Member.email == 'usazeus1@gmail.com').first()
                if branch_head:
                    rank_pct = int(bonus_rate * 100)
                    apply_payout(branch_head, rank_pool, 'RANK_BONUS',
                                 f'Unallocated {rank_name} Rank Bonus: ${rank_pool:.2f} ({rank_pct}% of ${purchase_amount:.2f}) allocated to TeloX gross profit | From {member.email} purchase',
                                 db, order_id)

        db.commit()
    except Exception as e:
        db.rollback()
        traceback.print_exc()
        raise e

def calculate_expected_payouts(member: models.Member, db: Session):
    return {
        "daily": 0,
        "weekly": 0,
        "monthly": 0
    }


def periodic_rank_recheck_loop(db_factory):
    """Background thread: every 10 minutes, re-evaluate all General-rank members
    who have 5+ sponsoring with purchases >= $500, promoting those who now meet
    the threshold (typically from downline growth since their last purchase)."""
    import time as _time
    _time.sleep(30)  # Wait for app to fully start
    while True:
        try:
            db = next(db_factory())
            try:
                generals = db.query(models.Member).filter(
                    models.Member.rank == 'General',
                    models.Member.highest_purchase >= 500,
                    models.Member.current_cycle_sales >= 3000
                ).all()
                promoted = 0
                for m in generals:
                    sp_count = db.query(models.Member).filter(
                        models.Member.sponsor_id == m.id,
                        models.Member.highest_purchase >= 500
                    ).count()
                    if sp_count < 5:
                        continue
                    left, right = _calc_leg_volumes(m.id, db)
                    if (left + right) >= 50000:
                        old_rank = m.rank
                        check_and_update_rank(m, db)
                        db.commit()
                        if m.rank != old_rank:
                            promoted += 1
                if promoted:
                    print(f"[Rank Recheck] Promoted {promoted} member(s) to higher rank")
            finally:
                db.close()
        except Exception as e:
            print(f"[Rank Recheck] Error: {e}")
        _time.sleep(600)  # Every 10 minutes
