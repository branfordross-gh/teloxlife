
import sys
import os
sys.path.append('/var/www/teloxlife/api')
import database, models, crud
from sqlalchemy.orm import Session

def fix_orphans_properly():
    db = next(database.get_db())
    
    # Find the top member
    top_member = db.query(models.Member).filter(models.Member.telox_id == 'LNGVDP').first()
    if not top_member:
        print("Top member LNGVDP not found!")
        return

    # First, unset all placement_id for members that might have been overlapped
    # To be safe, let's find everyone and if they have duplicates in (placement_id, position), we orphaned them again
    users = db.query(models.Member).all()
    seen = {} # (pid, pos) -> user_id
    
    for u in users:
        if u.placement_id:
            key = (str(u.placement_id), u.position)
            if key in seen:
                print(f"Collision detected: {u.email} and {seen[key]} at {key}. Orphaned {u.email}")
                u.placement_id = None
                u.upline_id = None
                u.position = None
            else:
                seen[key] = u.email
    
    db.commit()

    # Now re-find orphans
    orphans = db.query(models.Member).filter(
        models.Member.placement_id == None,
        models.Member.id != top_member.id
    ).all()

    print(f"Found {len(orphans)} true orphans to fix.")

    for orphan in orphans:
        print(f"Processing orphan: {orphan.email} ({orphan.telox_id})")
        # Find auto placement starting from top_member
        placement_id, position = crud.find_auto_placement(db, top_member.id)
        
        orphan.placement_id = placement_id
        orphan.upline_id = placement_id
        orphan.position = position
        
        print(f"  Placed under {placement_id} at {position}")
        db.commit() # Commit each time so find_auto_placement sees the update
    
    print("Proper consistency fix complete.")

if __name__ == "__main__":
    fix_orphans_properly()
