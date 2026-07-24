from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
import models, database
from sqlalchemy.orm import Session

router = APIRouter()

@router.get("/api/admin/debug-payout")
def debug_payout(db: Session = Depends(database.get_db)):
    system_units_calc = db.query(func.sum(func.floor(models.Member.accumulated_sales / 500))).scalar() or 0
    total_system_units = float(int(system_units_calc) + 100)
    
    return {
        "system_units_calc": float(system_units_calc),
        "total_system_units_denominator": total_system_units,
        "total_accumulated_sales": float(db.query(func.sum(models.Member.accumulated_sales)).scalar() or 0)
    }
