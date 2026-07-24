import re
from sqlalchemy.orm import Session
from database import SessionLocal
import models

def clean_username(name: str) -> str:
    if not name:
        return ""
    # Replace spaces, dots, hyphens, and slashes with underscores
    s = re.sub(r'[\s\.\-\/]+', '_', name.strip())
    # Keep only alphanumeric and underscores
    s = re.sub(r'[^a-zA-Z0-9_]', '', s)
    # Remove consecutive underscores
    s = re.sub(r'_+', '_', s)
    return s.strip('_')

def backfill():
    db = SessionLocal()
    try:
        members = db.query(models.Member).all()
        print(f"Total members in DB: {len(members)}")
        
        def needs_replacement(m):
            uname = m.username
            if not uname:
                return True
            uname_lower = uname.strip().lower()
            
            # 1. Length must be >= 4
            if len(uname_lower) < 4:
                return True
            
            # 2. Cannot be digits-only
            if uname_lower.isdigit():
                return True
                
            # 3. Cannot contain '@'
            if '@' in uname_lower:
                return True
                
            email_lower = m.email.strip().lower() if m.email else ''
            email_prefix = email_lower.split('@')[0] if email_lower else ''
            
            # 4. Cannot match email or email prefix
            if uname_lower == email_lower or uname_lower == email_prefix:
                return True
                
            # 5. Cannot contain placeholder prefixes
            placeholders = ('ajfarm', 'usazeus', 'khr')
            if any(p in uname_lower for p in placeholders):
                return True
                
            return False

        keep_pool = set()
        to_update = []
        
        for m in members:
            if needs_replacement(m):
                to_update.append(m)
            else:
                if m.username:
                    keep_pool.add(m.username.lower())

        print(f"Members keeping their usernames: {len(keep_pool)}")
        print(f"Members to be updated: {len(to_update)}")
        
        updated_count = 0
        for m in to_update:
            old_username = m.username
            
            # Step 1: try to clean full name
            base_username = clean_username(m.full_name)
            
            # Validate base_username
            def is_valid_candidate(name):
                if not name or len(name) < 4 or name.isdigit():
                    return False
                name_lower = name.lower()
                if any(p in name_lower for p in ('ajfarm', 'usazeus', 'khr')):
                    return False
                return True
                
            if not is_valid_candidate(base_username):
                # Try email prefix if valid
                email_prefix = m.email.split('@')[0] if m.email else ''
                clean_pref = clean_username(email_prefix)
                if is_valid_candidate(clean_pref):
                    base_username = clean_pref
                else:
                    # Fall back to user_telox_id
                    if m.telox_id:
                        base_username = f"user_{m.telox_id}"
                    else:
                        base_username = f"member_{m.email.split('@')[0]}" if m.email else f"member_{updated_count}"
                        base_username = clean_username(base_username)
                        if len(base_username) < 4:
                            base_username = f"user_{base_username}"
            
            # Ensure unique username
            candidate = base_username
            counter = 1
            while candidate.lower() in keep_pool:
                candidate = f"{base_username}_{counter}"
                counter += 1
            
            # Set the new username and add to keep_pool
            m.username = candidate
            keep_pool.add(candidate.lower())
            updated_count += 1
            print(f"[{updated_count}] Updated Member {m.email}: '{old_username}' -> '{candidate}' (Name: '{m.full_name}', TeloX ID: {m.telox_id})")
        
        if updated_count > 0:
            db.commit()
            print(f"\nSuccessfully updated and committed {updated_count} usernames to the database.")
        else:
            print("\nNo usernames needed updates.")
            
    except Exception as e:
        db.rollback()
        print(f"Error during backfill: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    backfill()
