from datetime import datetime, timezone
from typing import Optional, Dict, Any
from uuid import UUID
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict

# ===== LUCID ENUMS (Fixed for SQLAlchemy + Pydantic v2) =====
class LabelEnum(str, Enum):
    BENIGN = "benign"
    DDOS = "ddos"

class FeedbackTypeEnum(str, Enum):
    FALSE_POSITIVE = "false_positive"
    FALSE_NEGATIVE = "false_negative"
    CORRECT_DETECTION = "correct_detection"

# ===== LUCID Feature Schema (11 features [0,1]) =====
class LUCIDFeatures(BaseModel):
    """
    LUCID Tier-1 CNN input: 11 normalized features [0, 1]
    """
    FlowDuration: float = Field(..., ge=0, le=1)
    TotalFwdPackets: float = Field(..., ge=0, le=1)
    TotalBackwardPackets: float = Field(..., ge=0, le=1)
    FwdPacketss: float = Field(..., ge=0, le=1)
    BwdPacketss: float = Field(..., ge=0, le=1)
    FlowIATMean: float = Field(..., ge=0, le=1)
    FwdIATMean: float = Field(..., ge=0, le=1)
    BwdIATMean: float = Field(..., ge=0, le=1)
    FwdPacketLengthMean: float = Field(..., ge=0, le=1)
    BwdPacketLengthMean: float = Field(..., ge=0, le=1)
    PacketLengthMean: float = Field(..., ge=0, le=1)

# ===== Feedback Base Schema =====
class FeedbackBase(BaseModel):
    request_id: str = Field(..., min_length=1, max_length=128)
    client_id: Optional[str | UUID] = Field(None)

    model_name: str = Field(
        default="LUCID",
        max_length=64,
        json_schema_extra={"example": "LUCID"},
    )
    model_tier: str = Field(
        default="Tier-1",
        max_length=32,
        json_schema_extra={"example": "Tier-1"},
    )

    # FIXED: Proper Enum types instead of Literal
    predicted_label: LabelEnum = Field(..., json_schema_extra={"example": "ddos"})
    actual_label: LabelEnum = Field(..., json_schema_extra={"example": "benign"})
    feedback_type: FeedbackTypeEnum = Field(..., json_schema_extra={"example": "false_positive"})

    confidence_score: float = Field(
        ...,
        ge=0.0, le=1.0,
        description="LUCID sigmoid output [0, 1]",
        json_schema_extra={"example": 0.93},
    )

    comment: Optional[str] = Field(None, max_length=500)
    feature_values: Optional[LUCIDFeatures] = Field(None)
    
    # Flow identifiers
    flow_id: Optional[str] = Field(None, max_length=256)
    source_ip: Optional[str] = Field(None, max_length=45)
    destination_ip: Optional[str] = Field(None, max_length=45)
    source_port: Optional[str] = Field(None, max_length=10)
    destination_port: Optional[str] = Field(None, max_length=10)
    flow_start_time: Optional[datetime] = Field(None)

    model_config = ConfigDict(
        protected_namespaces=(),  # Fixes model_name warnings
        extra="forbid"
    )

# ===== Feedback Creation (Input) =====
class FeedbackCreate(FeedbackBase):
    """POST /feedback request schema"""
    
    @field_validator("comment")
    @classmethod
    def validate_comment_length(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 500:
            raise ValueError("comment must be <= 500 characters")
        return v

    @field_validator("feedback_type")
    @classmethod
    def validate_feedback_type_vs_labels(cls, v: FeedbackTypeEnum, info) -> FeedbackTypeEnum:
        """Semantic validation: feedback_type must match predicted/actual labels"""
        values = info.data
        predicted = values.get("predicted_label")
        actual = values.get("actual_label")

        if predicted is None or actual is None:
            return v

        # FIXED: Compare enum members, not strings
        if v == FeedbackTypeEnum.FALSE_POSITIVE and not (
            predicted == LabelEnum.DDOS and actual == LabelEnum.BENIGN
        ):
            raise ValueError("false_positive requires: predicted=ddos, actual=benign")
        
        if v == FeedbackTypeEnum.FALSE_NEGATIVE and not (
            predicted == LabelEnum.BENIGN and actual == LabelEnum.DDOS
        ):
            raise ValueError("false_negative requires: predicted=benign, actual=ddos")
        
        if v == FeedbackTypeEnum.CORRECT_DETECTION and predicted != actual:
            raise ValueError("correct_detection requires: predicted == actual")
        
        return v

# ===== Feedback Response (Output - FIXED!) =====
class FeedbackResponse(FeedbackBase):
    """GET response - FIXED for SQLAlchemy enum serialization"""
    model_config = ConfigDict(
        protected_namespaces=(),
        from_attributes=True,      # ORM mode
        use_enum_values=True       # Enum → string serialization
    )
    
    created_at: datetime = Field(...)

    @field_validator("created_at", mode="before")
    @classmethod
    def ensure_utc(cls, v):
        if isinstance(v, datetime):
            if v.tzinfo is None:
                return v.replace(tzinfo=timezone.utc)
            return v.astimezone(timezone.utc)
        return v

# ===== LUCID Summary Dashboard =====
class FeedbackSummary(BaseModel):
    """GET /feedback/summary response"""
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )
    
    total_count: int = Field(..., description="Total feedback entries")
    false_positives: int = Field(...)
    false_negatives: int = Field(...)
    correct_detections: int = Field(...)
    accuracy_estimate: float = Field(..., ge=0, le=1)
    
    # LUCID-specific metrics
    benign_predicted_count: int = Field(...)
    ddos_predicted_count: int = Field(...)
    avg_confidence_benign: float = Field(..., ge=0, le=1)
    avg_confidence_ddos: float = Field(..., ge=0, le=1)
