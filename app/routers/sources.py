"""
API endpoints for source management.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Source
from app.schemas import SourceCreate, SourceResponse

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.post("", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
def create_source(
    source_data: SourceCreate,
    db: Session = Depends(get_db)
):
    """Create a new source."""
    source = Source(
        name=source_data.name,
        external_id=source_data.external_id
    )
    
    try:
        db.add(source)
        db.commit()
        db.refresh(source)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source with external_id '{source_data.external_id}' already exists"
        )
    
    return source


@router.get("", response_model=List[SourceResponse])
def get_sources(db: Session = Depends(get_db)):
    """Get list of all sources."""
    sources = db.query(Source).all()
    return sources
