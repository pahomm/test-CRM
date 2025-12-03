"""
API endpoints for operator management.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Operator
from app.schemas import OperatorCreate, OperatorUpdate, OperatorResponse

router = APIRouter(prefix="/api/operators", tags=["operators"])


@router.post("", response_model=OperatorResponse, status_code=status.HTTP_201_CREATED)
def create_operator(
    operator_data: OperatorCreate,
    db: Session = Depends(get_db)
):
    """Create a new operator."""
    operator = Operator(
        name=operator_data.name,
        is_active=operator_data.is_active,
        max_load=operator_data.max_load,
        current_load=0
    )
    
    db.add(operator)
    db.commit()
    db.refresh(operator)
    
    return operator


@router.get("", response_model=List[OperatorResponse])
def get_operators(db: Session = Depends(get_db)):
    """Get list of all operators."""
    operators = db.query(Operator).all()
    return operators


@router.patch("/{operator_id}", response_model=OperatorResponse)
def update_operator(
    operator_id: int,
    operator_data: OperatorUpdate,
    db: Session = Depends(get_db)
):
    """Update operator parameters."""
    operator = db.query(Operator).filter(Operator.id == operator_id).first()
    
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Operator with id {operator_id} not found"
        )
    
    if operator_data.is_active is not None:
        operator.is_active = operator_data.is_active
    
    if operator_data.max_load is not None:
        operator.max_load = operator_data.max_load
    
    db.commit()
    db.refresh(operator)
    
    return operator
