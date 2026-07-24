from fastapi import FastAPI, Depends, HTTPException, Body
from sqlalchemy.orm import Session
import models, database, schemas, telox_logic as logic, daily_dividends
from sqlalchemy import func
import traceback

app = FastAPI()

def is_admin(user): return True # Placeholder for actual logic

@app.post("/api/admin/transactions")
def admin_get_transactions(req: dict = Body(None), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    try:
        tx_type = req.get("tx_type") if req else None
        if not is_admin(current_user):
            raise HTTPException(status_code=403, detail="Unauthorized")
        query = db.query(models.Transaction)
        if tx_type:
            if tx_type == "DIVIDEND_ALL":
                query = query.filter(models.Transaction.tx_type.in_(["COMMISSION", "DIVIDEND", "DAILY_BONUS", "WEEKLY_BONUS", "MONTHLY_BONUS"]))
            else:
                query = query.filter(models.Transaction.tx_type == tx_type)
        txns = query.order_by(models.Transaction.created_at.desc()).limit(200).all()
        res = []
        for t in txns:
            m = db.query(models.Member).filter(models.Member.id == t.member_id).first()
            res.append({"id": str(t.id), "user_email": m.email if m else "Unknown", "tx_type": t.tx_type, "amount": float(t.amount), "description": t.description, "created_at": t.created_at.isoformat() if t.created_at else None})
        return res
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/debug-payout")
def debug_payout(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user): raise HTTPException(status_code=403, detail="Unauthorized")
    system_units_calc = db.query(func.sum(func.floor(models.Member.accumulated_sales / 500))).scalar() or 0
    total_system_units = float(int(system_units_calc) + 100)
    return {
        "system_units_calc": float(system_units_calc),
        "total_system_units_denominator": total_system_units,
        "total_accumulated_sales": float(db.query(func.sum(models.Member.accumulated_sales)).scalar() or 0)
    }
