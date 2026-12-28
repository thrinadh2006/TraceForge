from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user

from app.models.user1 import User
from app.models.notification1 import NotificationDelivery

from app.schemas.notification import NotificationResponse


router = APIRouter()


@router.get(
    "/",
    response_model=list[NotificationResponse]
)
def get_notifications(

    notification_status: str | None = Query(
        default=None,
        alias="status"
    ),

    limit: int = Query(
        default=50,
        ge=1,
        le=200
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    query = (
        db.query(NotificationDelivery)
        .filter(
            NotificationDelivery.user_id == current_user.id
        )
    )

    if notification_status:

        allowed_statuses = [
            "pending",
            "processing",
            "sent",
            "failed"
        ]

        if notification_status not in allowed_statuses:

            from fastapi import HTTPException

            raise HTTPException(
                status_code=400,
                detail="Invalid notification status."
            )

        query = query.filter(
            NotificationDelivery.status == notification_status
        )

    return (
        query
        .order_by(
            NotificationDelivery.created_at.desc()
        )
        .limit(limit)
        .all()
    )