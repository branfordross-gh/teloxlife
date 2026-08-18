import re

path = '/var/www/teloxlife/api/main.py'
with open(path) as f:
    content = f.read()

old = '''    high_ranks = ['1 Star', '2 Star', '3 Star', 'Director', 'Master', 'Globalist']
    users = db.query(models.Member).filter(models.Member.rank.in_(high_ranks)).all()
    
    member_map = {}
    all_users = db.query(models.Member.id, models.Member.email, models.Member.telox_id).all()
    for m_id, m_email, m_telox_id in all_users:
        if m_telox_id:
            member_map[m_id] = f"{m_telox_id} ({m_email})"
            
    result = []
    for u in users:
        def get_downline_sales(member_id):
            children = db.query(models.Member).filter(models.Member.parent_id == member_id).all()
            total = sum(float(c.accumulated_sales or 0) for c in children)
            for c in children:
                total += get_downline_sales(c.id)
            return total

        def get_current_rank_date(member, rank_name):
            rank_tx = db.query(models.Transaction.created_at).filter(
                models.Transaction.member_id == member.id,
                models.Transaction.tx_type == 'RANK_BONUS',
                models.Transaction.description.ilike(f'{rank_name}%')
            ).order_by(models.Transaction.created_at.asc()).first()
            if rank_tx:
                return rank_tx[0]
            first_order = db.query(models.Order.created_at).filter(
                models.Order.member_id == member.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.asc()).first()
            if first_order:
                return first_order[0]
            return member.created_at

        result.append({
            "id": str(u.id),
            "email": u.email,
            "telox_id": u.telox_id,
            "full_name": u.full_name,
            "rank": u.rank,
            "status": u.status,
            "is_admin": u.is_admin,
            "center": u.center,
            "branch": u.branch,
            "cash_wallet": float(u.cash_wallet or 0),
            "accumulated_income": float(u.accumulated_income or 0),
            "accumulated_sales": float(u.accumulated_sales or 0),
            "downline_sales": get_downline_sales(u.id),
            "sponsor_id": str(u.sponsor_id) if u.sponsor_id else None,
            "sponsor_info": member_map.get(u.sponsor_id, "") if u.sponsor_id else "",
            "qualified_at": get_current_rank_date(u, u.rank).isoformat() if u.rank else None,
            "is_frozen": u.is_frozen or False
        })
        
    return result'''

new = '''    high_ranks = ['1 Star', '2 Star', '3 Star', 'Director', 'Master', 'Globalist']
    users = db.query(models.Member).filter(models.Member.rank.in_(high_ranks)).all()
    
    member_map = {}
    all_users = db.query(models.Member.id, models.Member.email, models.Member.telox_id).all()
    for m_id, m_email, m_telox_id in all_users:
        if m_telox_id:
            member_map[m_id] = f"{m_telox_id} ({m_email})"

    # Build the full tree once in memory and compute every member's total downline
    # sales bottom-up (single pass, no per-node DB queries).
    all_ids = [m_id for m_id, _, _ in all_users]
    sales_by_id = {}
    children_map = {}
    rows = db.query(models.Member.id, models.Member.parent_id, models.Member.accumulated_sales).all()
    for m_id, m_parent_id, m_sales in rows:
        sales_by_id[m_id] = float(m_sales or 0)
        if m_parent_id is not None:
            children_map.setdefault(m_parent_id, []).append(m_id)
    downline_sales = {mid: 0.0 for mid in all_ids}
    # Iterative post-order traversal so deep trees cannot hit Python recursion limits.
    for root_id in all_ids:
        stack = [(root_id, False)]
        while stack:
            node, visited = stack.pop()
            kids = children_map.get(node, [])
            if visited:
                downline_sales[root_id] += sales_by_id.get(node, 0.0)
                for k in kids:
                    downline_sales[root_id] += downline_sales[k]
            else:
                stack.append((node, True))
                for k in kids:
                    stack.append((k, False))

    result = []
    for u in users:
        def get_current_rank_date(member, rank_name):
            rank_tx = db.query(models.Transaction.created_at).filter(
                models.Transaction.member_id == member.id,
                models.Transaction.tx_type == 'RANK_BONUS',
                models.Transaction.description.ilike(f'{rank_name}%')
            ).order_by(models.Transaction.created_at.asc()).first()
            if rank_tx:
                return rank_tx[0]
            first_order = db.query(models.Order.created_at).filter(
                models.Order.member_id == member.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.asc()).first()
            if first_order:
                return first_order[0]
            return member.created_at

        result.append({
            "id": str(u.id),
            "email": u.email,
            "telox_id": u.telox_id,
            "full_name": u.full_name,
            "rank": u.rank,
            "status": u.status,
            "is_admin": u.is_admin,
            "center": u.center,
            "branch": u.branch,
            "cash_wallet": float(u.cash_wallet or 0),
            "accumulated_income": float(u.accumulated_income or 0),
            "accumulated_sales": float(u.accumulated_sales or 0),
            "downline_sales": downline_sales.get(u.id, 0.0),
            "sponsor_id": str(u.sponsor_id) if u.sponsor_id else None,
            "sponsor_info": member_map.get(u.sponsor_id, "") if u.sponsor_id else "",
            "qualified_at": get_current_rank_date(u, u.rank).isoformat() if u.rank else None,
            "is_frozen": u.is_frozen or False
        })
        
    return result'''

if old not in content:
    print('ERROR: old block not found')
    raise SystemExit(1)

content = content.replace(old, new, 1)
with open(path, 'w') as f:
    f.write(content)
print('OK: endpoint replaced')
