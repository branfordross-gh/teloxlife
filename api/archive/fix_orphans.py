
import sys
import os
sys.path.append('/var/www/teloxlife/api')
import database, models, crud
from sqlalchemy.orm import Session

def fix_orphans():
    db = next(database.get_db())
    
    # Find the top member
    top_member = db.query(models.Member).filter(models.Member.telox_id == 'LNGVDP').first()
    if not top_member:
        print("Top member LNGVDP not found!")
        return

    print(f"Top member: {top_member.email} ({top_member.telox_id}) ID: {top_member.id}")

    # Find all members with no placement_id (excluding top member)
    orphans = db.query(models.Member).filter(
        models.Member.placement_id == None,
        models.Member.id != top_member.id
    ).all()

    print(f"Found {len(orphans)} orphans.")

    for orphan in orphans:
        print(f"Processing orphan: {orphan.email} ({orphan.telox_id})")
        # Find auto placement starting from top_member
        placement_id, position = crud.find_auto_placement(db, top_member.id)
        
        orphan.placement_id = placement_id
        orphan.upline_id = placement_id
        orphan.position = position
        
        print(f"  Placed under {placement_id} at {position}")
    
    db.commit()
    print("Consistency fix complete.")

if __name__ == "__main__":
    fix_orphans()
