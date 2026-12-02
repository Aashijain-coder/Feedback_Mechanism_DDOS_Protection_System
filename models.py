from sqlalchemy import Column, String, Float, DateTime, Enum, UniqueConstraint, JSON
from sqlalchemy.types import Boolean
from sqlalchemy.sql import func
from .database import Base
import enum


class FeedbackTypeEnum(str, enum.Enum):
    false_positive = "false_positive"
    false_negative = "false_negative"
    correct_detection = "correct_detection"


class LabelEnum(str, enum.Enum):
    benign = "benign"
    ddos = "ddos"


class Feedback(Base):
    """
    ORM model for LUCID Tier-1 DDoS detection feedback.
    Extended to capture raw feature values for model retraining/tuning.
    """

    __tablename__ = "feedback"

    # Unique identifier from LUCID inference pipeline
    request_id = Column(String(128), primary_key=True, index=True)

    # Client/tenant/deployment identifier
    client_id = Column(String(128), nullable=True, index=True)

    model_name = Column(String(64), nullable=False, index=True, default="LUCID")
    model_tier = Column(String(32), nullable=False, index=True, default="Tier-1")

    # LUCID model outputs
    predicted_label = Column(Enum(LabelEnum), nullable=False)
    actual_label = Column(Enum(LabelEnum), nullable=False)
    confidence_score = Column(Float, nullable=False)  # Sigmoid output [0,1]

    # Feedback categorization
    feedback_type = Column(Enum(FeedbackTypeEnum), nullable=False)
    comment = Column(String(500), nullable=True)

    # LUCID's 11 feature values (for root-cause analysis and retraining)
    # Stored as JSON for flexibility and easy querying
    feature_values = Column(JSON, nullable=True, doc="Dict of 11 LUCID Tier-1 features")

    # Network flow identifiers (optional, for traceability)
    flow_id = Column(String(256), nullable=True, index=True, doc="5-tuple: src_ip:src_port-dst_ip:dst_port-protocol")
    source_ip = Column(String(45), nullable=True)  # IPv4 or IPv6
    destination_ip = Column(String(45), nullable=True)
    source_port = Column(String(10), nullable=True)
    destination_port = Column(String(10), nullable=True)

    # Temporal markers
    flow_start_time = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.datetime("now", "utc"),
        index=True,
    )

    # Pipeline state
    processed = Column(Boolean, nullable=False, server_default="0", doc="Whether feedback used for retraining")

    __table_args__ = (
        UniqueConstraint("request_id", name="uq_feedback_request_id"),
    )
