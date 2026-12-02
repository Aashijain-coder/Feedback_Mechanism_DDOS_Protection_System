from sqlalchemy.orm import Session
from sqlalchemy import select, func
from . import models, schemas


def create_feedback(db: Session, feedback_in: schemas.FeedbackCreate) -> models.Feedback:
    """Create and store feedback with LUCID feature values."""
    db_obj = models.Feedback(
        request_id=feedback_in.request_id,
        client_id=str(feedback_in.client_id) if feedback_in.client_id is not None else None,
        model_name=feedback_in.model_name,
        model_tier=feedback_in.model_tier,
        predicted_label=feedback_in.predicted_label,
        actual_label=feedback_in.actual_label,
        confidence_score=feedback_in.confidence_score,
        feedback_type=feedback_in.feedback_type,
        comment=feedback_in.comment,
        feature_values=feedback_in.feature_values.model_dump() if feedback_in.feature_values else None,
        flow_id=feedback_in.flow_id,
        source_ip=feedback_in.source_ip,
        destination_ip=feedback_in.destination_ip,
        source_port=feedback_in.source_port,
        destination_port=feedback_in.destination_port,
        flow_start_time=feedback_in.flow_start_time,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def get_feedback_by_request_id(db: Session, request_id: str) -> models.Feedback | None:
    """Retrieve feedback by request ID."""
    stmt = select(models.Feedback).where(models.Feedback.request_id == request_id)
    return db.execute(stmt).scalar_one_or_none()


def get_feedback_summary(
    db: Session,
    model_name: str = "LUCID",
    model_tier: str = "Tier-1",
) -> schemas.FeedbackSummary:
    """
    Generate comprehensive feedback summary with LUCID-specific metrics.
    """
    Feedback = models.Feedback

    # Query all feedback for this model/tier
    stmt = select(Feedback).where(
        Feedback.model_name == model_name,
        Feedback.model_tier == model_tier,
    )
    rows = db.execute(stmt).scalars().all()
    total = len(rows)

    if total == 0:
        return schemas.FeedbackSummary(
            total_count=0,
            false_positives=0,
            false_negatives=0,
            correct_detections=0,
            accuracy_estimate=0.0,
            benign_predicted_count=0,
            ddos_predicted_count=0,
            avg_confidence_benign=0.0,
            avg_confidence_ddos=0.0,
        )

    # Count feedback types
    fp = sum(1 for r in rows if r.feedback_type == models.FeedbackTypeEnum.false_positive)
    fn = sum(1 for r in rows if r.feedback_type == models.FeedbackTypeEnum.false_negative)
    correct = sum(1 for r in rows if r.feedback_type == models.FeedbackTypeEnum.correct_detection)

    # LUCID-specific metrics
    benign_pred = sum(1 for r in rows if r.predicted_label == models.LabelEnum.benign)
    ddos_pred = sum(1 for r in rows if r.predicted_label == models.LabelEnum.ddos)

    benign_confidences = [r.confidence_score for r in rows if r.predicted_label == models.LabelEnum.benign]
    ddos_confidences = [r.confidence_score for r in rows if r.predicted_label == models.LabelEnum.ddos]

    avg_conf_benign = sum(benign_confidences) / len(benign_confidences) if benign_confidences else 0.0
    avg_conf_ddos = sum(ddos_confidences) / len(ddos_confidences) if ddos_confidences else 0.0

    accuracy = correct / total if total > 0 else 0.0

    return schemas.FeedbackSummary(
        total_count=total,
        false_positives=fp,
        false_negatives=fn,
        correct_detections=correct,
        accuracy_estimate=accuracy,
        benign_predicted_count=benign_pred,
        ddos_predicted_count=ddos_pred,
        avg_confidence_benign=avg_conf_benign,
        avg_confidence_ddos=avg_conf_ddos,
    )
