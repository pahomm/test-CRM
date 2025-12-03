"""
API endpoints for leads and statistics.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.database import get_db
from app.models import Lead, Request, Operator, Source
from app.schemas import LeadResponse, RequestListItem, DistributionStats, OperatorStats, SourceStats

router = APIRouter(tags=["leads"])


@router.get("/api/leads", response_model=List[LeadResponse])
def get_leads(db: Session = Depends(get_db)):
    """Get list of all leads."""
    leads = db.query(Lead).all()
    return leads


@router.get("/api/leads/{lead_id}/requests", response_model=List[RequestListItem])
def get_lead_requests(
    lead_id: int,
    db: Session = Depends(get_db)
):
    """Get all requests for a specific lead."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lead with id {lead_id} not found"
        )
    
    requests = db.query(Request).filter(
        Request.lead_id == lead_id
    ).order_by(Request.created_at.desc()).all()
    
    return requests


@router.get("/api/stats/distribution", response_model=DistributionStats)
def get_distribution_stats(db: Session = Depends(get_db)):
    """Get distribution statistics."""
    operator_stats = db.query(
        Operator.id.label('operator_id'),
        Operator.name.label('operator_name'),
        func.count(Request.id).label('total_requests'),
        func.sum(case((Request.status == 'open', 1), else_=0)).label('open_requests'),
        func.sum(case((Request.status == 'closed', 1), else_=0)).label('closed_requests')
    ).outerjoin(
        Request, Operator.id == Request.operator_id
    ).group_by(
        Operator.id, Operator.name
    ).all()
    
    source_stats = db.query(
        Source.id.label('source_id'),
        Source.name.label('source_name'),
        func.count(Request.id).label('total_requests'),
        func.sum(case((Request.status == 'open', 1), else_=0)).label('open_requests'),
        func.sum(case((Request.status == 'closed', 1), else_=0)).label('closed_requests')
    ).outerjoin(
        Request, Source.id == Request.source_id
    ).group_by(
        Source.id, Source.name
    ).all()
    
    by_operator = [
        OperatorStats(
            operator_id=stat.operator_id,
            operator_name=stat.operator_name,
            total_requests=stat.total_requests or 0,
            open_requests=stat.open_requests or 0,
            closed_requests=stat.closed_requests or 0
        )
        for stat in operator_stats
    ]
    
    by_source = [
        SourceStats(
            source_id=stat.source_id,
            source_name=stat.source_name,
            total_requests=stat.total_requests or 0,
            open_requests=stat.open_requests or 0,
            closed_requests=stat.closed_requests or 0
        )
        for stat in source_stats
    ]
    
    return DistributionStats(
        by_operator=by_operator,
        by_source=by_source
    )
