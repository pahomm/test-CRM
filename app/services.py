"""
Business logic services for the CRM system.
"""
import random
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from app.models import Operator, Source, OperatorSource, Lead, Request


class DistributionService:
    """Service for lead distribution logic."""

    @staticmethod
    def _get_or_create_lead(
        db: Session,
        external_id: str,
        contact_info: Optional[str] = None
    ) -> Lead:
        lead = db.query(Lead).filter(Lead.external_id == external_id).first()
        
        if not lead:
            lead = Lead(external_id=external_id, contact_info=contact_info)
            db.add(lead)
            db.flush()
        elif contact_info and not lead.contact_info:
            lead.contact_info = contact_info
            
        return lead

    @staticmethod
    def _get_available_operators(db: Session, source_id: int) -> List[Tuple[Operator, int]]:
        results = db.query(Operator, OperatorSource.weight).join(
            OperatorSource,
            Operator.id == OperatorSource.operator_id
        ).filter(
            OperatorSource.source_id == source_id,
            Operator.is_active == True,
            Operator.current_load < Operator.max_load
        ).all()
        
        return [(operator, weight) for operator, weight in results]

    @staticmethod
    def _weighted_random_choice(operators_with_weights: List[Tuple[Operator, int]]) -> Optional[Operator]:
        if not operators_with_weights:
            return None
        
        operators, weights = zip(*operators_with_weights)
        total_weight = sum(weights)
        rand_value = random.uniform(0, total_weight)
        
        cumulative = 0
        for operator, weight in operators_with_weights:
            cumulative += weight
            if rand_value <= cumulative:
                return operator
        
        return operators[-1]

    @staticmethod
    def create_request(
        db: Session,
        lead_external_id: str,
        source_external_id: str,
        contact_info: Optional[str] = None,
        additional_data: Optional[str] = None
    ) -> Tuple[Request, Optional[str]]:
        lead = DistributionService._get_or_create_lead(db, lead_external_id, contact_info)
        
        source = db.query(Source).filter(Source.external_id == source_external_id).first()
        if not source:
            raise ValueError(f"Source with external_id '{source_external_id}' not found")
        
        available_operators = DistributionService._get_available_operators(db, source.id)
        operator = DistributionService._weighted_random_choice(available_operators)
        
        request = Request(
            lead_id=lead.id,
            source_id=source.id,
            operator_id=operator.id if operator else None,
            status='open',
            additional_data=additional_data
        )
        db.add(request)
        
        warning = None
        if operator:
            operator.current_load += 1
        else:
            warning = "No available operators for this source"
        
        db.commit()
        db.refresh(request)
        
        return request, warning
