"""
API endpoints for request management.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Request, Operator
from app.schemas import RequestCreate, RequestUpdateStatus, RequestResponse, RequestListItem
from app.services import DistributionService

router = APIRouter(prefix="/api/requests", tags=["requests"])


@router.post("", response_model=RequestResponse, status_code=status.HTTP_201_CREATED)
def create_request(
    request_data: RequestCreate,
    db: Session = Depends(get_db)
):
    """Create a new request with automatic operator assignment."""
    try:
        request, warning = DistributionService.create_request(
            db=db,
            lead_external_id=request_data.lead_external_id,
            source_external_id=request_data.source_external_id,
            contact_info=request_data.contact_info,
            additional_data=request_data.additional_data
        )
        
        return {
            "id": request.id,
            "lead_id": request.lead_id,
            "source_id": request.source_id,
            "operator_id": request.operator_id,
            "operator_name": request.operator.name if request.operator else None,
            "status": request.status,
            "created_at": request.created_at,
            "additional_data": request.additional_data,
            "warning": warning
        }
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.patch("/{request_id}", response_model=RequestResponse)
def update_request_status(
    request_id: int,
    status_data: RequestUpdateStatus,
    db: Session = Depends(get_db)
):
    """Update request status."""
    request = db.query(Request).filter(Request.id == request_id).first()
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request with id {request_id} not found"
        )
    
    old_status = request.status
    new_status = status_data.status
    request.status = new_status
    
    if old_status == 'open' and new_status == 'closed' and request.operator_id:
        operator = db.query(Operator).filter(Operator.id == request.operator_id).first()
        if operator and operator.current_load > 0:
            operator.current_load -= 1
    
    db.commit()
    db.refresh(request)
    
    return {
        "id": request.id,
        "lead_id": request.lead_id,
        "source_id": request.source_id,
        "operator_id": request.operator_id,
        "operator_name": request.operator.name if request.operator else None,
        "status": request.status,
        "created_at": request.created_at,
        "additional_data": request.additional_data,
        "warning": None
    }


@router.get("", response_model=List[RequestListItem])
def get_requests(
    operator_id: Optional[int] = None,
    source_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get list of requests with optional filters."""
    query = db.query(Request)
    
    if operator_id is not None:
        query = query.filter(Request.operator_id == operator_id)
    
    if source_id is not None:
        query = query.filter(Request.source_id == source_id)
    
    if status is not None:
        if status not in ['open', 'closed']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Status must be 'open' or 'closed'"
            )
        query = query.filter(Request.status == status)
    
    return query.order_by(Request.created_at.desc()).all()
