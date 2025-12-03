"""
Pydantic schemas for API request and response validation.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Operator Schemas
# ============================================================================

class OperatorCreate(BaseModel):
    """Schema for creating a new operator."""
    name: str = Field(..., min_length=1, description="Operator name")
    is_active: bool = Field(default=True, description="Whether the operator is active")
    max_load: int = Field(..., gt=0, description="Maximum number of active requests")


class OperatorUpdate(BaseModel):
    """Schema for updating an operator."""
    is_active: Optional[bool] = Field(None, description="Whether the operator is active")
    max_load: Optional[int] = Field(None, gt=0, description="Maximum number of active requests")


class OperatorResponse(BaseModel):
    """Schema for operator response."""
    id: int
    name: str
    is_active: bool
    max_load: int
    current_load: int

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Source Schemas
# ============================================================================

class SourceCreate(BaseModel):
    """Schema for creating a new source."""
    name: str = Field(..., min_length=1, description="Source name")
    external_id: str = Field(..., min_length=1, description="Unique external identifier")


class SourceResponse(BaseModel):
    """Schema for source response."""
    id: int
    name: str
    external_id: str

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# OperatorSource (Assignment) Schemas
# ============================================================================

class AssignmentCreate(BaseModel):
    """Schema for creating an operator-source assignment."""
    operator_id: int = Field(..., gt=0, description="Operator ID")
    source_id: int = Field(..., gt=0, description="Source ID")
    weight: int = Field(..., gt=0, description="Weight for distribution (must be > 0)")


class AssignmentUpdate(BaseModel):
    """Schema for updating an assignment weight."""
    weight: int = Field(..., gt=0, description="Weight for distribution (must be > 0)")


class AssignmentResponse(BaseModel):
    """Schema for assignment response."""
    id: int
    operator_id: int
    source_id: int
    weight: int

    model_config = ConfigDict(from_attributes=True)


class AssignmentWithOperator(BaseModel):
    """Schema for assignment with operator details."""
    id: int
    operator_id: int
    operator_name: str
    weight: int

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Lead Schemas
# ============================================================================

class LeadResponse(BaseModel):
    """Schema for lead response."""
    id: int
    external_id: str
    contact_info: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Request Schemas
# ============================================================================

class RequestCreate(BaseModel):
    """Schema for creating a new request."""
    lead_external_id: str = Field(..., min_length=1, description="External ID of the lead")
    source_external_id: str = Field(..., min_length=1, description="External ID of the source")
    contact_info: Optional[str] = Field(None, description="Contact information for the lead")
    additional_data: Optional[str] = Field(None, description="Additional data for the request")


class RequestUpdateStatus(BaseModel):
    """Schema for updating request status."""
    status: str = Field(..., pattern="^(open|closed)$", description="Request status: 'open' or 'closed'")


class RequestResponse(BaseModel):
    """Schema for request response."""
    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    status: str
    created_at: datetime
    additional_data: Optional[str] = None
    warning: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RequestListItem(BaseModel):
    """Schema for request in list view."""
    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Statistics Schemas
# ============================================================================

class OperatorStats(BaseModel):
    """Schema for operator statistics."""
    operator_id: int
    operator_name: str
    total_requests: int
    open_requests: int
    closed_requests: int


class SourceStats(BaseModel):
    """Schema for source statistics."""
    source_id: int
    source_name: str
    total_requests: int
    open_requests: int
    closed_requests: int


class DistributionStats(BaseModel):
    """Schema for distribution statistics."""
    by_operator: list[OperatorStats]
    by_source: list[SourceStats]
