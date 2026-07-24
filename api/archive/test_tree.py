import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import SessionLocal
import models

db = SessionLocal()
users = db.query(models.Member).all()
children_map = {}
roots = []
for u in users:
    children_map[str(u.id)] = []
for u in users:
    if u.sponsor_id:
        if str(u.sponsor_id) in children_map:
            children_map[str(u.sponsor_id)].append(u)
    else:
        roots.append(u)

def build_node(member):
    return {
        "email": member.email,
        "children": [build_node(c) for c in children_map.get(str(member.id), [])]
    }

res = [build_node(r) for r in roots]
print(type(res), len(res))
