
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.config import COURSE_MATERIAL_MAX_FILE_SIZE
from app.core.faculty_security import get_approved_faculty
from app.database.connection import get_db
from app.database.models import User
from app.schemas.course_material import CourseMaterialResponse
from app.services import faculty_material_service

router = APIRouter(
    prefix="/api/faculty/batches",
    tags=["Faculty Batch Materials"],
)


def _handle_service_error(error: ValueError):
    message = str(error)

    if message == "Batch not found":
        code = status.HTTP_404_NOT_FOUND
    elif message.startswith(("PDF files", "MP4 video files")):
        code = status.HTTP_413_CONTENT_TOO_LARGE
    elif message.startswith(
        (
            "Only PDF",
            "File content does not match",
            "Uploaded MIME type does not match",
        )
    ):
        code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    else:
        code = status.HTTP_400_BAD_REQUEST

    raise HTTPException(
        status_code=code,
        detail=message,
    ) from error


@router.post(
    "/{batch_id}/materials",
    response_model=CourseMaterialResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_batch_material(
    batch_id: UUID,
    file: UploadFile = File(...),
    title: str | None = Form(default=None, max_length=200),
    description: str | None = Form(default=None, max_length=2000),
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A filename is required",
        )

    content = await file.read(
        COURSE_MATERIAL_MAX_FILE_SIZE + 1
    )

    if len(content) > COURSE_MATERIAL_MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded file exceeds the maximum size",
        )

    try:
        return faculty_material_service.upload_batch_material(
            db=db,
            batch_id=batch_id,
            faculty_id=faculty.id,
            filename=file.filename,
            content=content,
            content_type=file.content_type,
            title=title,
            description=description,
        )
    except ValueError as error:
        _handle_service_error(error)


@router.get(
    "/{batch_id}/materials",
    response_model=list[CourseMaterialResponse],
)
def list_my_batch_materials(
    batch_id: UUID,
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    try:
        return faculty_material_service.list_batch_materials(
            db=db,
            batch_id=batch_id,
            faculty_id=faculty.id,
        )
    except ValueError as error:
        _handle_service_error(error)
