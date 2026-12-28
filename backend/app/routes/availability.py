from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session

from app.database import get_db

from app.dependencies.auth import get_current_user

from app.models.user1 import User

from app.schemas.availability1 import AvailabilityResponse

from app.services.availability_service import calculate_availability


router = APIRouter()


# --------------------------------------------------
# GET API AVAILABILITY ANALYTICS
# --------------------------------------------------

@router.get(
    "/",
    response_model=AvailabilityResponse
)
def get_availability(

    period_days: int = Query(
        default=30,
        ge=1,
        le=365
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    availability = calculate_availability(

        db=db,

        user_id=current_user.id,

        period_days=period_days

    )

    return availability