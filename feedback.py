from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from .. import schemas, crud

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post(
    "",
    response_model=schemas.FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit LUCID feedback with optional feature details",
)
def submit_feedback(
    payload: schemas.FeedbackCreate,
    db: Session = Depends(get_db),
):
    """
    Submit feedback for a LUCID Tier-1 prediction.

    **Example request:**
    ```
    {
      "request_id": "req-2025-12-30-001",
      "client_id": "client-alpha",
      "model_name": "LUCID",
      "model_tier": "Tier-1",
      "predicted_label": "ddos",
      "actual_label": "benign",
      "confidence_score": 0.92,
      "feedback_type": "false_positive",
      "comment": "Legitimate burst traffic from CDN",
      "feature_values": {
        "FlowDuration": 0.125,
        "TotalFwdPackets": 0.00004,
        "TotalBackwardPackets": 0.000037,
        "FwdPacketss": 0.003788,
        "BwdPacketss": 0.001514,
        "FlowIATMean": 0.0115,
        "FwdIATMean": 0.0207,
        "BwdIATMean": 0.0128,
        "FwdPacketLengthMean": 0.0199,
        "BwdPacketLengthMean": 0.1016,
        "PacketLengthMean": 0.1516
      },
      "flow_id": "192.168.1.100:54321-10.0.0.50:80-TCP",
      "source_ip": "192.168.1.100",
      "destination_ip": "10.0.0.50",
      "source_port": "54321",
      "destination_port": "80"
    }
    ```

    **Validation:**
    - Prevents duplicate request_id
    - Enforces feedback_type consistency with labels
    - Validates all 11 features in [0,1] range if provided
    """
    existing = crud.get_feedback_by_request_id(db, payload.request_id)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Feedback for request_id '{payload.request_id}' already exists",
        )

    fb = crud.create_feedback(db, payload)
    return fb


@router.get(
    "/{request_id}",
    response_model=schemas.FeedbackResponse,
    summary="Retrieve feedback by LUCID request ID",
)
def get_feedback(
    request_id: str,
    db: Session = Depends(get_db),
):
    """Retrieve detailed feedback and feature values for a specific LUCID prediction."""
    fb = crud.get_feedback_by_request_id(db, request_id)
    if fb is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No feedback found for request_id '{request_id}'",
        )
    return fb


@router.get(
    "/summary",
    response_model=schemas.FeedbackSummary,
    summary="LUCID Tier-1 feedback summary and metrics",
)
def get_feedback_summary(
    model_name: str = "LUCID",
    model_tier: str = "Tier-1",
    db: Session = Depends(get_db),
):
    """
    Get comprehensive feedback summary including:
    - Accuracy estimate
    - False positive / negative counts
    - Prediction distribution (benign vs DDoS)
    - Average confidence scores per label
    
    Useful for model evaluation and trust scoring.
    """
    summary = crud.get_feedback_summary(db, model_name=model_name, model_tier=model_tier)
    return summary


@router.get(
    "/false-positives",
    response_model=list[schemas.FeedbackResponse],
    summary="List all false positives for LUCID",
)
def list_false_positives(
    model_name: str = "LUCID",
    model_tier: str = "Tier-1",
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Retrieve false positives (model predicted DDoS, actually benign).
    Useful for root-cause analysis and model tuning.
    """
    from sqlalchemy import select
    from .. import models

    stmt = (
        select(models.Feedback)
        .where(
            models.Feedback.model_name == model_name,
            models.Feedback.model_tier == model_tier,
            models.Feedback.feedback_type == models.FeedbackTypeEnum.false_positive,
        )
        .limit(limit)
    )
    results = db.execute(stmt).scalars().all()
    return results


@router.get(
    "/false-negatives",
    response_model=list[schemas.FeedbackResponse],
    summary="List all false negatives for LUCID",
)
def list_false_negatives(
    model_name: str = "LUCID",
    model_tier: str = "Tier-1",
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Retrieve false negatives (model predicted benign, actually DDoS).
    Critical for security: analyze why DDoS attacks were missed.
    """
    from sqlalchemy import select
    from .. import models

    stmt = (
        select(models.Feedback)
        .where(
            models.Feedback.model_name == model_name,
            models.Feedback.model_tier == model_tier,
            models.Feedback.feedback_type == models.FeedbackTypeEnum.false_negative,
        )
        .limit(limit)
    )
    results = db.execute(stmt).scalars().all()
    return results
