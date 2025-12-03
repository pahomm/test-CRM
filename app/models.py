"""
SQLAlchemy models for the CRM system.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.database import Base


class Operator(Base):
    """
    Operator model - represents a staff member who handles lead requests.
    """
    __tablename__ = "operators"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    max_load = Column(Integer, nullable=False)
    current_load = Column(Integer, default=0, nullable=False)

    # Relationships
    assignments = relationship("OperatorSource", back_populates="operator", cascade="all, delete-orphan")
    requests = relationship("Request", back_populates="operator")

    def __repr__(self):
        return f"<Operator(id={self.id}, name='{self.name}', active={self.is_active}, load={self.current_load}/{self.max_load})>"


class Source(Base):
    """
    Source model - represents a channel (bot) through which leads contact the system.
    """
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    external_id = Column(String, unique=True, nullable=False, index=True)

    # Relationships
    assignments = relationship("OperatorSource", back_populates="source", cascade="all, delete-orphan")
    requests = relationship("Request", back_populates="source")

    def __repr__(self):
        return f"<Source(id={self.id}, name='{self.name}', external_id='{self.external_id}')>"


class OperatorSource(Base):
    """
    OperatorSource model - represents the assignment of an operator to a source with a weight.
    The weight determines the probability of assigning this operator for requests from this source.
    """
    __tablename__ = "operator_sources"

    id = Column(Integer, primary_key=True, index=True)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    weight = Column(Integer, nullable=False)

    # Relationships
    operator = relationship("Operator", back_populates="assignments")
    source = relationship("Source", back_populates="assignments")

    # Unique constraint: one operator can be assigned to a source only once
    __table_args__ = (
        UniqueConstraint('operator_id', 'source_id', name='uq_operator_source'),
        Index('idx_operator_source', 'operator_id', 'source_id'),
    )

    def __repr__(self):
        return f"<OperatorSource(id={self.id}, operator_id={self.operator_id}, source_id={self.source_id}, weight={self.weight})>"


class Lead(Base):
    """
    Lead model - represents an end client who can contact through different sources.
    """
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, unique=True, nullable=False, index=True)
    contact_info = Column(Text, nullable=True)

    # Relationships
    requests = relationship("Request", back_populates="lead")

    def __repr__(self):
        return f"<Lead(id={self.id}, external_id='{self.external_id}')>"


class Request(Base):
    """
    Request model - represents a specific contact from a lead through a source.
    """
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=True)
    status = Column(String, default='open', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    additional_data = Column(Text, nullable=True)

    # Relationships
    lead = relationship("Lead", back_populates="requests")
    source = relationship("Source", back_populates="requests")
    operator = relationship("Operator", back_populates="requests")

    # Indexes for common queries
    __table_args__ = (
        Index('idx_request_operator', 'operator_id'),
        Index('idx_request_source', 'source_id'),
        Index('idx_request_status', 'status'),
        Index('idx_request_created_at', 'created_at'),
    )

    def __repr__(self):
        return f"<Request(id={self.id}, lead_id={self.lead_id}, source_id={self.source_id}, operator_id={self.operator_id}, status='{self.status}')>"
