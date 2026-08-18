import re

with open('/var/www/teloxlife/api/main.py', 'r') as f:
    content = f.read()

impersonation_endpoint = '''

@app.post("/api/admin/users/{user_id}/impersonate")
def impersonate_member(user_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Generate a JWT token to impersonate a member for order entry / testing.
    Admin only. Returns access token that can be used in another browser."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Member not found")
    if target_user.is_admin:
        raise HTTPException(status_code=400, detail="Cannot impersonate another admin")
    if target_user.is_frozen:
        raise HTTPException(status_code=400, detail="Cannot impersonate frozen member")

    from auth import create_access_token
    token = create_access_token(data={"sub": target_user.email})
    
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target_user.id),
        action="IMPERSONATE_MEMBER",
        new_value=f"Generated impersonation token for {target_user.email} ({target_user.telox_id})"
    )
    db.add(admin_log)
    db.commit()
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "member": {
            "id": str(target_user.id),
            "email": target_user.email,
            "telox_id": target_user.telox_id,
            "full_name": target_user.full_name,
            "center": target_user.center,
            "branch": target_user.branch
        }
    }

'''

# Insert after unfreeze_member function
pattern = r'(return \{"message": "Member unfrozen successfully", "is_frozen": False\})'
replacement = r'\1' + impersonation_endpoint

new_content = re.sub(pattern, replacement, content)

with open('/var/www/teloxlife/api/main.py', 'w') as f:
    f.write(new_content)

print("Added impersonation endpoint")
