import os
import sys
import uuid
import random
import string
from decimal import Decimal

# Add current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

users_data = [
    # Image 1
    {"id": "BT2005", "name": "부자부모", "sales": 3000, "sponsor": None},
    {"id": "Happy", "name": "조인수", "sales": 2800, "sponsor": "BT2005"},
    {"id": "Happy1", "name": "김희수", "sales": 500, "sponsor": "Happy"},
    {"id": "Mana", "name": "명관식", "sales": 500, "sponsor": "Happy"},
    {"id": "umi0316", "name": "정윤희", "sales": 5500, "sponsor": "Happy"},
    {"id": "usaStar", "name": "남희선", "sales": 500, "sponsor": "umi0316"},
    {"id": "TVOT5C1IP1P", "name": "황인성", "sales": 500, "sponsor": "Happy"},
    {"id": "HYR068f", "name": "함용주", "sales": 1000, "sponsor": "BT2005"},
    {"id": "Youngkim", "name": "김영도", "sales": 1000, "sponsor": "HYR068f"},
    {"id": "Siliconvalley", "name": "카일윤", "sales": 500, "sponsor": "Youngkim"},
    {"id": "Littlyhwang", "name": "Littlyhwang", "sales": 3000, "sponsor": "Siliconvalley"},
    {"id": "Jm001", "name": "김진", "sales": 200, "sponsor": "Littlyhwang"},
    {"id": "Limpo80", "name": "임명희", "sales": 500, "sponsor": "HYR068f"},
    {"id": "united1", "name": "강영환", "sales": 1000, "sponsor": "HYR068f"},
    {"id": "united2", "name": "남현지", "sales": 3000, "sponsor": "HYR068f"},
    {"id": "united3", "name": "송원영", "sales": 500, "sponsor": "HYR068f"},
    {"id": "Dream1", "name": "고장석", "sales": 500, "sponsor": "HYR068f"},
    
    # Image 2
    {"id": "Hope", "name": "오신수", "sales": 1000, "sponsor": "BT2005"},
    {"id": "Lasvegas", "name": "황은희", "sales": 500, "sponsor": "Hope"},
    {"id": "Sook6284", "name": "김숙희", "sales": 500, "sponsor": "Lasvegas"},
    {"id": "SKinn", "name": "김선희", "sales": 1000, "sponsor": "Hope"},
    {"id": "Grace", "name": "강은화", "sales": 2500, "sponsor": "SKinn"},
    {"id": "usaSook0656", "name": "최숙영", "sales": 500, "sponsor": "Grace"},
    {"id": "3Hkim", "name": "김경미", "sales": 1000, "sponsor": "Hope"},
    {"id": "Jongwoon", "name": "윤종원", "sales": 5800, "sponsor": "Hope"},
    {"id": "per9424", "name": "백해영", "sales": 900, "sponsor": "Jongwoon"},
    {"id": "Jonghee", "name": "박종희", "sales": 800, "sponsor": "per9424"},
    {"id": "CS01283", "name": "최성문", "sales": 3500, "sponsor": "Hope"},
    {"id": "Tma6184", "name": "고미선", "sales": 800, "sponsor": "CS01283"},
    
    # Image 3
    {"id": "Jackie", "name": "유언니", "sales": 1500, "sponsor": "Hope"},
    {"id": "Soonmyeo", "name": "가순미", "sales": 3000, "sponsor": "Jackie"},
    {"id": "USA004", "name": "포트마이어스", "sales": 1000, "sponsor": "Soonmyeo"},
    {"id": "Lee6061", "name": "이춘명", "sales": 1000, "sponsor": "USA004"},
    {"id": "LY3030", "name": "이영자", "sales": 900, "sponsor": "Jackie"},
    {"id": "LHT6184", "name": "이하자", "sales": 500, "sponsor": "Jackie"},
    {"id": "KKS6820", "name": "김경숙", "sales": 3000, "sponsor": "LHT6184"},
    {"id": "KJ4871", "name": "곽지현", "sales": 1500, "sponsor": "KKS6820"},
    {"id": "OG2791", "name": "오기동", "sales": 500, "sponsor": "Jackie"},
    {"id": "HSH5111", "name": "홍성환", "sales": 1000, "sponsor": "OG2791"},
    {"id": "Yooli", "name": "박유리", "sales": 500, "sponsor": "Jackie"},
    {"id": "KSP260", "name": "김상필", "sales": 900, "sponsor": "Yooli"},
    {"id": "OS4163", "name": "오상근", "sales": 500, "sponsor": "KSP260"},
    {"id": "OJ1346", "name": "오지혜", "sales": 500, "sponsor": "Jackie"},
    {"id": "GH1346", "name": "강해나", "sales": 200, "sponsor": "OJ1346"},
    {"id": "JJ1346", "name": "전재희", "sales": 500, "sponsor": "Jackie"},
    {"id": "KyJ1266", "name": "김용자", "sales": 200, "sponsor": "JJ1346"},
    {"id": "Youngshee", "name": "박영희", "sales": 500, "sponsor": "Jackie"},
    {"id": "LBD001", "name": "이복덕", "sales": 500, "sponsor": "Youngshee"},
    {"id": "Jm4456", "name": "Jm4456", "sales": 500, "sponsor": "Jackie"},
    
    # Image 4
    {"id": "PowerE", "name": "Power E", "sales": 0, "sponsor": "BT2005"},
    {"id": "Sarang", "name": "강수양", "sales": 1000, "sponsor": "PowerE"},
    {"id": "Ching", "name": "조원국", "sales": 1000, "sponsor": "Sarang"},
    {"id": "KYH001", "name": "KYH001", "sales": 1000, "sponsor": "Ching"},
    {"id": "V001", "name": "V001", "sales": 1000, "sponsor": "KYH001"},
    {"id": "KYH002", "name": "KYH002", "sales": 1000, "sponsor": "Ching"},
    {"id": "P001", "name": "P001", "sales": 1000, "sponsor": "KYH002"},
    {"id": "Charleen", "name": "Charleen", "sales": 600, "sponsor": "PowerE"},
    {"id": "Thjuworld", "name": "Thjuworld", "sales": 500, "sponsor": "PowerE"},
    {"id": "Jounghwa", "name": "Jounghwa", "sales": 3500, "sponsor": "PowerE"},
    {"id": "Usagreen", "name": "김명숙", "sales": 5000, "sponsor": "Jounghwa"},
    {"id": "Joon122f", "name": "Joon122f", "sales": 500, "sponsor": "PowerE"},
    {"id": "GraceChoi", "name": "최미화", "sales": 800, "sponsor": "Joon122f"},
    {"id": "usacap", "name": "앤지캡", "sales": 800, "sponsor": "GraceChoi"},
    {"id": "Graceoh", "name": "오세희", "sales": 800, "sponsor": "usacap"},
    {"id": "Dawoon58", "name": "Dawoon58", "sales": 4000, "sponsor": "PowerE"},
    {"id": "usatree", "name": "주연호", "sales": 5800, "sponsor": "Dawoon58"},
    
    {"id": "QuantumD", "name": "QuantumD", "sales": 0, "sponsor": "BT2005"},
    {"id": "usahope", "name": "이호수", "sales": 1000, "sponsor": "QuantumD"},
    {"id": "Sun001", "name": "Sun001", "sales": 0, "sponsor": "QuantumD"},
    {"id": "Sun002", "name": "Sun002", "sales": 0, "sponsor": "QuantumD"},
    {"id": "Global", "name": "이현주", "sales": 3000, "sponsor": "QuantumD"},
    {"id": "usa001", "name": "정명숙", "sales": 5000, "sponsor": "Global"},
    {"id": "Rose", "name": "박선배", "sales": 800, "sponsor": "QuantumD"},
    {"id": "HW9393", "name": "황동규", "sales": 500, "sponsor": "Rose"},
    {"id": "YSH001", "name": "양수연", "sales": 320, "sponsor": "HW9393"},
    {"id": "Fast", "name": "현선희", "sales": 800, "sponsor": "QuantumD"},
    {"id": "Mama88", "name": "유선아", "sales": 1000, "sponsor": "QuantumD"},
    {"id": "TigerMichael", "name": "강환성", "sales": 500, "sponsor": "Mama88"},
    {"id": "Water", "name": "이미희", "sales": 800, "sponsor": "TigerMichael"},
    {"id": "Fime", "name": "박동남", "sales": 800, "sponsor": "QuantumD"},
    {"id": "Global2", "name": "이현주", "sales": 4500, "sponsor": "Fime"},
    {"id": "Global1", "name": "Global1", "sales": 3000, "sponsor": "QuantumD"},
]

def seed_db():
    db = SessionLocal()
    
    # To map IDs to UUIDs
    id_map = {}
    
    try:
        # First pass: Create users
        for u in users_data:
            email = f"{u['id'].lower()}@teloxnetwork.com"
            existing = db.query(models.Member).filter(models.Member.email == email).first()
            if existing:
                id_map[u['id']] = existing.id
                continue
                
            rank = "General"
            if u['sales'] >= 10000: rank = "3 Star"
            elif u['sales'] >= 5000: rank = "2 Star"
            elif u['sales'] >= 1000: rank = "1 Star"
                
            new_user = models.Member(
                email=email,
                hashed_password="$2b$12$yI21sM8FFNzPoKIwi8F.B.eLdZ50Wr5jSSyoq49S4znI8v4vzzv8a",
                full_name=u['name'],
                telox_id=u['id'],
                rank=rank,
                accumulated_sales=Decimal(str(u['sales'])),
                is_active=True,
                status="active"
            )
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            id_map[u['id']] = new_user.id
            print(f"Created user {u['name']} ({u['id']})")

        # Second pass: Link sponsors
        for u in users_data:
            if u['sponsor'] and u['sponsor'] in id_map:
                user_record = db.query(models.Member).filter(models.Member.id == id_map[u['id']]).first()
                if user_record and not user_record.sponsor_id:
                    user_record.sponsor_id = id_map[u['sponsor']]
                    # We can set placement to be the same as sponsor for this simple import
                    user_record.placement_id = id_map[u['sponsor']]
                    # Randomize left/right for binary tree
                    user_record.position = random.choice(['LEFT', 'RIGHT'])
                    db.commit()
                    print(f"Linked {u['name']} under {u['sponsor']}")
                    
        print("Network import complete.")

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
