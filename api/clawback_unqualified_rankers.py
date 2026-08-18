import database, models
from sqlalchemy import func
from decimal import Decimal

def run_clawback(dry_run=True):
    db = database.SessionLocal()
    try:
        # Get Branch Head account
        branch_head = db.query(models.Member).filter(models.Member.email == 'usazeus1@gmail.com').first()
        if not branch_head:
            print("Error: Branch head usazeus1@gmail.com not found!")
            return

        members = db.query(models.Member).filter(models.Member.email != 'usazeus1@gmail.com').all()
        
        print(f"Running clawback (dry_run={dry_run})...")
        total_recovered = Decimal('0.00')
        
        for m in members:
            # Count direct sponsors with real purchase activity (>= $500).
            # Empty/new accounts (sponsored but no purchase >= $500) do NOT count.
            sponsoring_count = db.query(models.Member).filter(
                models.Member.sponsor_id == m.id,
                models.Member.highest_purchase >= 500
            ).count()
            
            # Sum current rank bonuses
            rank_bonus_sum = db.query(func.sum(models.Transaction.amount)).filter(
                models.Transaction.member_id == m.id,
                models.Transaction.tx_type.in_(['RANK_BONUS', 'RANK_BONUS_REVERSAL'])
            ).scalar() or 0
            
            rank_bonus_sum = Decimal(str(rank_bonus_sum))
            
            if rank_bonus_sum <= 0:
                continue
                
            # Check qualifications
            is_qualified = True
            reasons = []
            
            # Star ranker check (needs >= 5 direct sponsors and >= 500 self purchase)
            if float(m.accumulated_sales) < 500:
                is_qualified = False
                reasons.append("Self purchase < $500")
            elif sponsoring_count < 5:
                is_qualified = False
                reasons.append(f"Sponsor count {sponsoring_count} < 5")
                
            if not is_qualified:
                print(f"Clawback target: {m.email}")
                print(f"  - Reasons: {reasons}")
                print(f"  - Stored Rank: {m.rank}")
                print(f"  - Net Rank Bonus: ${rank_bonus_sum}")
                print(f"  - Wallet before: ${m.cash_wallet}")
                
                # Perform updates
                new_member_wallet = m.cash_wallet - rank_bonus_sum
                new_member_income = m.accumulated_income - rank_bonus_sum
                
                print(f"  - Member wallet after clawback: ${new_member_wallet}")
                print(f"  - Member accumulated income after clawback: ${new_member_income}")
                
                total_recovered += rank_bonus_sum
                
                if not dry_run:
                    # Deduct from member
                    m.cash_wallet = new_member_wallet
                    m.accumulated_income = new_member_income
                    m.current_cycle_income = max(Decimal('0.00'), (m.current_cycle_income or Decimal('0')) - rank_bonus_sum)
                    
                    # Create Reversal Transaction
                    reversal_tx = models.Transaction(
                        member_id=m.id,
                        tx_type='RANK_BONUS_REVERSAL',
                        amount=-rank_bonus_sum,
                        description=f"Incentive Clawback Reversal (1 Star Rank Bonus reversed): -${rank_bonus_sum:.2f}. Member is unqualified: {', '.join(reasons)}."
                    )
                    db.add(reversal_tx)
                    
                    # Create Recovery Transaction on Branch Head
                    recovery_tx = models.Transaction(
                        member_id=branch_head.id,
                        tx_type='RANK_BONUS',
                        amount=rank_bonus_sum,
                        description=f"Clawback Recovery: +${rank_bonus_sum:.2f} rank bonus recovered from unqualified member {m.email}."
                    )
                    db.add(recovery_tx)
                    
        print(f"\nTotal recovered rank bonuses to move to Branch Head: ${total_recovered}")
        print(f"Branch Head wallet before: ${branch_head.cash_wallet}")
        print(f"Branch Head wallet after: ${branch_head.cash_wallet + total_recovered}")
        
        if not dry_run:
            branch_head.cash_wallet += total_recovered
            branch_head.accumulated_income += total_recovered
            db.commit()
            print("Clawback successfully applied and saved to Database!")
        else:
            print("Dry run complete. No database changes were made.")
            
    except Exception as e:
        db.rollback()
        print(f"Error during clawback: {e}")
        raise e
    finally:
        db.close()

if __name__ == '__main__':
    import sys
    dry = True
    if len(sys.argv) > 1 and sys.argv[1] == 'apply':
        dry = False
    run_clawback(dry_run=dry)
