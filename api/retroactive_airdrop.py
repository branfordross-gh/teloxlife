import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from decimal import Decimal

# Add current directory to path to import models
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import models

DATABASE_URL = "postgresql://postgres:a1066727@localhost/teloxlife"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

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
GAS_COST_RATE = Decimal("0.0013")

def run_retroactive():
    db = SessionLocal()
    try:
        # First clear all existing coin distributions
        db.execute(text("DELETE FROM transactions WHERE tx_type = 'COIN_AIRDROP'"))
        db.execute(text("UPDATE members SET telox_coins = 0"))
        
        # 1. Get ALL POINTS_EARNED transactions individually
        result = db.execute(text("SELECT member_id, amount FROM transactions WHERE tx_type = 'POINTS_EARNED'"))
        
        for row in result:
            member_id = row[0]
            points_acquired = float(row[1])
            
            member = db.query(models.Member).filter(models.Member.id == member_id).first()
            if not member:
                continue
            
            awarded_coins = 0
            matched_threshold = 0
            
            for threshold, coins in sorted(COIN_THRESHOLDS, key=lambda x: x[0], reverse=True):
                if points_acquired >= threshold:
                    awarded_coins = coins
                    matched_threshold = threshold
                    break
                    
            if awarded_coins > 0:
                gas_cost = Decimal(str(awarded_coins)) * GAS_COST_RATE
                net_coins = Decimal(str(awarded_coins)) - gas_cost
                member.telox_coins += net_coins
                
                db.add(models.Transaction(
                    member_id=member.id,
                    tx_type='COIN_AIRDROP',
                    amount=net_coins,
                    description=f'Retroactive TeloX Coin Airdrop for acquiring {points_acquired} Pts (Tier: {matched_threshold} Pts, {awarded_coins} coins - 0.13% gas)'
                ))
                print(f"Awarded {net_coins} coins to {member.email} for {points_acquired} Pts transaction (Tier {matched_threshold})")
            
        db.commit()
        print("Retroactive per-sale airdrop completed successfully.")
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    run_retroactive()
