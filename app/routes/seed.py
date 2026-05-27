from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.seed import SeedResultOut
from app.utils.seed_generator import seed_demo_data, reset_demo_data

router = APIRouter(tags=["seed"])


@router.post("/seed", response_model=SeedResultOut)
def create_seed(db: Session = Depends(get_db)):
    result = seed_demo_data(db)
    return SeedResultOut(**result)


@router.post("/seed/reset", response_model=SeedResultOut)
def reset_seed(db: Session = Depends(get_db)):
    reset_demo_data(db)
    result = seed_demo_data(db, orders_count=120)
    return SeedResultOut(**result)
