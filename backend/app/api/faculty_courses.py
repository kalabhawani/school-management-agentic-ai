from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.faculty_security import get_current_faculty
from app.database.connection import get_db
from app.database.models import User
from app.schemas.course import CourseResponse
from app.services import faculty_course_service


router = APIRouter(
    prefix="/api/faculty/courses",
    tags=["Faculty Courses"],
)


@router.get(
    "",
    response_model=list[CourseResponse],
)
def list_my_assigned_courses(
    db: Session = Depends(get_db),
    current_faculty: User = Depends(get_current_faculty),
):
    return faculty_course_service.get_assigned_courses(
        db=db,
        faculty_id=current_faculty.id,
    )