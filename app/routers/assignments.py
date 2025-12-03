"""
API endpoints for operator-source assignment management.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import OperatorSource, Operator, Source
from app.schemas import AssignmentCreate, AssignmentUpdate, AssignmentResponse, AssignmentWithOperator

router = APIRouter(prefix="/api", tags=["assignments"])


@router.post("/assignments", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_assignment(
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db)
):
    """Create operator-source assignment."""
    operator = db.query(Operator).filter(Operator.id == assignment_data.operator_id).first()
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Operator with id {assignment_data.operator_id} not found"
        )
    
    source = db.query(Source).filter(Source.id == assignment_data.source_id).first()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with id {assignment_data.source_id} not found"
        )
    
    assignment = OperatorSource(
        operator_id=assignment_data.operator_id,
        source_id=assignment_data.source_id,
        weight=assignment_data.weight
    )
    
    try:
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Assignment already exists for operator {assignment_data.operator_id} and source {assignment_data.source_id}"
        )
    
    return assignment


@router.put("/assignments/{assignment_id}", response_model=AssignmentResponse)
def update_assignment_weight(
    assignment_id: int,
    assignment_data: AssignmentUpdate,
    db: Session = Depends(get_db)
):
    """Update assignment weight."""
    assignment = db.query(OperatorSource).filter(OperatorSource.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assignment with id {assignment_id} not found"
        )
    
    assignment.weight = assignment_data.weight
    
    db.commit()
    db.refresh(assignment)
    
    return assignment


@router.delete("/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db)
):
    """Delete operator-source assignment."""
    assignment = db.query(OperatorSource).filter(OperatorSource.id == assignment_id).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assignment with id {assignment_id} not found"
        )
    
    db.delete(assignment)
    db.commit()
    
    return None


@router.get("/sources/{source_id}/assignments", response_model=List[AssignmentWithOperator])
def get_source_assignments(
    source_id: int,
    db: Session = Depends(get_db)
):
    """Get all operator assignments for a source."""
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with id {source_id} not found"
        )
    
    assignments = db.query(OperatorSource, Operator).join(
        Operator, OperatorSource.operator_id == Operator.id
    ).filter(
        OperatorSource.source_id == source_id
    ).all()
    
    result = []
    for assignment, operator in assignments:
        result.append({
            "id": assignment.id,
            "operator_id": operator.id,
            "operator_name": operator.name,
            "weight": assignment.weight
        })
    
    return result
