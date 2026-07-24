import os
import sys
from decimal import Decimal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models
from reconcile_member_cycles import simulate_member

def run():
    # Let's mock a member and events
    class MockMember:
        def __init__(self):
            self.id = "mock-id"
            self.rank = "General"
            
    member = MockMember()
    
    # Let's create mock events list
    # 1. Order at 10:00: $3000
    # 2. Commission at 11:00: $3000
    # 3. Commission at 12:00: $3000 -> reaches $6000 cap!
    # 4. Commission at 13:00: $1000 -> ignored (cap reached)
    # 5. Order at 14:00: $3000 -> Renewal 1! Sales should reset to $3000, income to $0
    # 6. Commission at 15:00: $6000 -> reaches $6000 cap!
    # 7. Order at 16:00: $3000 -> Renewal 2! Sales should reset to $3000, income to $0
    # 8. Commission at 17:00: $2000
    # 9. Order at 18:00: $2000 -> Upgrade! Sales should become $5000, income remains $2000
    
    events = [
        ('ORDER', 1, Decimal('3000.00'), None),
        ('TX', 2, Decimal('3000.00'), None),
        ('TX', 3, Decimal('3000.00'), None),
        ('TX', 4, Decimal('0.00'), None), # capped at $6000, so actual payout was 0
        ('ORDER', 5, Decimal('3000.00'), None),
        ('TX', 6, Decimal('6000.00'), None),
        ('ORDER', 7, Decimal('3000.00'), None),
        ('TX', 8, Decimal('2000.00'), None),
        ('ORDER', 9, Decimal('2000.00'), None),
    ]
    
    current_cycle_sales = Decimal('0.00')
    current_cycle_income = Decimal('0.00')
    
    for ev_type, dt, val, obj in events:
        if ev_type == 'ORDER':
            personal_purchase = current_cycle_sales
            mult = Decimal('0.64')
            if personal_purchase >= Decimal('3000'):
                mult = Decimal('2.0')
            cap = personal_purchase * mult
            
            print(f"ORDER: val={val} | Before: Sales={current_cycle_sales}, Income={current_cycle_income}, Cap={cap}")
            
            if personal_purchase > 0 and current_cycle_income >= cap:
                current_cycle_sales = val
                current_cycle_income = Decimal('0.00')
                print(f"  -> RENEWAL! Sales reset to {current_cycle_sales}")
            else:
                current_cycle_sales += val
                print(f"  -> UPGRADE/INITIAL! Sales became {current_cycle_sales}")
        elif ev_type == 'TX':
            current_cycle_income = max(Decimal('0.00'), current_cycle_income + val)
            print(f"TX: val={val} | Income became {current_cycle_income}")
            
    print(f"FINAL STATE: Sales={current_cycle_sales}, Income={current_cycle_income}")

if __name__ == '__main__':
    run()
