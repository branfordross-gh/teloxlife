import sys
from decimal import Decimal
import telox_logic

def add_airdrop_logic():
    with open('/var/www/teloxlife/api/telox_logic.py', 'r') as f:
        content = f.read()

    airdrop_code = '''
COIN_THRESHOLDS = [
    (500, 50),
    (1000, 100),
    (3000, 600),
    (5000, 1200),
    (10000, 2500),
    (20000, 6000),
    (30000, 8000),
    (40000, 13000)
]
GAS_COST_RATE = 0.0013 # 0.13%

def check_coin_airdrop(member, points_acquired, db, order=None):
    awarded_coins = 0
    matched_threshold = 0
    for threshold, coins in sorted(COIN_THRESHOLDS, key=lambda x: x[0], reverse=True):
        if points_acquired >= threshold:
            awarded_coins = coins
            matched_threshold = threshold
            break
            
    if awarded_coins > 0:
        gas_cost = float(awarded_coins) * GAS_COST_RATE
        net_coins = float(awarded_coins) - gas_cost
        member.telox_coins += Decimal(str(net_coins))
        
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order.id if order else None,
            tx_type='COIN_AIRDROP',
            amount=Decimal(str(net_coins)),
            description=f'TeloX Coin Airdrop for acquiring {points_acquired} Pts (Tier: {matched_threshold} Pts, {awarded_coins} coins - 0.13% gas)'
        ))
'''
    # Insert code after imports
    insert_idx = content.find('RANK_QUALIFICATIONS')
    if insert_idx != -1:
        content = content[:insert_idx] + airdrop_code + '\n' + content[insert_idx:]

    # Update process_purchase to call check_coin_airdrop
    call_str = "check_coin_airdrop(member, float(points), db, order=order)"
    if call_str not in content:
        content = content.replace(
            "award_points(member, points, db, f'Points earned from ${order_total:.2f} purchase', order=order)",
            "award_points(member, points, db, f'Points earned from ${order_total:.2f} purchase', order=order)\n    check_coin_airdrop(member, float(points), db, order=order)"
        )
        
    with open('/var/www/teloxlife/api/telox_logic.py', 'w') as f:
        f.write(content)

if __name__ == "__main__":
    add_airdrop_logic()
