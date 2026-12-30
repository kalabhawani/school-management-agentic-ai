import logging
import re
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import (
    COURSE_MATERIAL_MAX_FILE_SIZE,
    COURSE_MATERIAL_MAX_FILES_PER_COURSE,
    COURSE_MATERIAL_MAX_PDFS_PER_COURSE,
    COURSE_MATERIAL_MAX_VIDEOS_PER_COURSE,
    COURSE_MATERIAL_PDF_MAX_FILE_SIZE,
    COURSE_MATERIAL_STORAGE_DIR,
    COURSE_MATERIAL_VIDEO_MAX_FILE_SIZE,
)
from app.database.models import (
    CourseBatch,
    CourseBatchStatus,
    CourseMaterial,
    CourseMaterialStatus,
    User,
)
from app.services.storage_service import get_storage_service


logger = logging.getLogger(__name__)


ALLOWED_MATERIAL_TYPES = {
    ".pdf": "application/pdf",
    ".mp4": "video/mp4",
}


def _sanitize_filename(filename: str) -> str:
    normalized = filename.replace("\\", "/")
    basename = Path(normalized).name
    basename = re.sub(r"[\x00-\x1f\x7f]", "", basename)
    basename = basename.strip()

    if not basename or basename in {".", ".."}:
        raise ValueError("A valid filename is required")

    suffix = Path(basename).suffix.lower()

    if suffix not in ALLOWED_MATERIAL_TYPES:
        raise ValueError("Only PDF and MP4 files are allowed")

    stem = Path(basename).stem.strip() or "material"
    return f"{stem[:240]}{suffix}"


def _validate_file_signature(
    extension: str,
    content: bytes,
) -> None:
    if not content:
        raise ValueError("Uploaded file is empty")

    if extension == ".pdf":
        # PDF headers are expected near the beginning of the file.
        if b"%PDF-" not in content[:1024]:
            raise ValueError(
                "File content does not match a valid PDF"
            )

    elif extension == ".mp4" and (
        len(content) < 12 or content[4:8] != b"ftyp"
    ):
        raise ValueError(
            "File content does not match a valid MP4"
        )


def _get_owned_batch(
    db: Session,
    batch_id: uuid.UUID,
    faculty_id: uuid.UUID,
) -> CourseBatch:
    batch = (
        db.query(CourseBatch)
        .filter(
            CourseBatch.id == batch_id,
            CourseBatch.faculty_id == faculty_id,
        )
        .first()
    )

    if batch is None:
        raise ValueError("Batch not found")

    return batch


def upload_batch_material(
    db: Session,
    batch_id: uuid.UUID,
    faculty_id: uuid.UUID,
    filename: str,
    content: bytes,
    content_type: str | None = None,
    title: str | None = None,
    description: str | None = None,
) -> CourseMaterial:
    batch = _get_owned_batch(
        db,
        batch_id,
        faculty_id,
    )

    if batch.status not in {
        CourseBatchStatus.DRAFT,
        CourseBatchStatus.CHANGES_REQUESTED,
        CourseBatchStatus.REJECTED,
    }:
        raise ValueError(
            "Materials can only be changed while the course is a draft or returned for changes"
        )

    if len(content) > COURSE_MATERIAL_MAX_FILE_SIZE:
        raise ValueError("Uploaded file exceeds the maximum size")

    safe_filename = _sanitize_filename(filename)
    extension = Path(safe_filename).suffix.lower()

    file_limit = (
        COURSE_MATERIAL_PDF_MAX_FILE_SIZE
        if extension == ".pdf"
        else COURSE_MATERIAL_VIDEO_MAX_FILE_SIZE
    )
    file_type_label = "PDF" if extension == ".pdf" else "MP4 video"
    expected_content_type = ALLOWED_MATERIAL_TYPES[extension]

    if content_type and content_type.lower() != expected_content_type:
        raise ValueError(
            "Uploaded MIME type does not match the file extension"
        )

    if len(content) > file_limit:
        limit_mb = file_limit / (1024 * 1024)
        raise ValueError(
            f"{file_type_label} files must be {limit_mb:g} MB or smaller"
        )

    # Lock the faculty row so simultaneous uploads cannot exceed the quota.
    db.query(User).filter(
        User.id == faculty_id
    ).with_for_update().one()

    active_materials = (
        db.query(CourseMaterial)
        .filter(CourseMaterial.faculty_id == faculty_id)
        .all()
    )

    if len(active_materials) >= COURSE_MATERIAL_MAX_FILES_PER_COURSE:
        raise ValueError(
            f"A faculty member can have at most "
            f"{COURSE_MATERIAL_MAX_FILES_PER_COURSE} uploaded materials"
        )

    matching_type_count = sum(
        1
        for item in active_materials
        if item.content_type == ALLOWED_MATERIAL_TYPES[extension]
    )

    type_limit = (
        COURSE_MATERIAL_MAX_PDFS_PER_COURSE
        if extension == ".pdf"
        else COURSE_MATERIAL_MAX_VIDEOS_PER_COURSE
    )

    if matching_type_count >= type_limit:
        raise ValueError(
            f"A faculty member can have at most {type_limit} "
            f"{'PDF documents' if extension == '.pdf' else 'MP4 videos'}"
        )

    _validate_file_signature(extension, content)

    material_title = (title or "").strip()

    if not material_title:
        material_title = Path(safe_filename).stem

    material_title = material_title[:200]

    clean_description = (description or "").strip() or None

    storage_key = f"{batch.id}/{uuid.uuid4().hex}{extension}"

    material = CourseMaterial(
        course_id=batch.course_id,
        batch_id=batch.id,
        faculty_id=faculty_id,
        title=material_title,
        description=clean_description,
        original_filename=safe_filename,
        storage_key=storage_key,
        content_type=ALLOWED_MATERIAL_TYPES[extension],
        file_size=len(content),
        status=CourseMaterialStatus.PENDING,
    )

    storage = get_storage_service(
        local_root=COURSE_MATERIAL_STORAGE_DIR,
    )

    object_uploaded = False

    try:
        storage.put_bytes(
            key=storage_key,
            content=content,
            content_type=ALLOWED_MATERIAL_TYPES[extension],
        )
        object_uploaded = True

        db.add(material)
        db.commit()
        db.refresh(material)

    except Exception:
        db.rollback()

        if object_uploaded:
            try:
                storage.delete_object(storage_key)
            except Exception:
                logger.exception(
                    "Failed to clean up uploaded material object: %s",
                    storage_key,
                )

        raise

    return material


def list_batch_materials(
    db: Session,
    batch_id: uuid.UUID,
    faculty_id: uuid.UUID,
) -> list[CourseMaterial]:
    _get_owned_batch(
        db,
        batch_id,
        faculty_id,
    )

    return (
        db.query(CourseMaterial)
        .filter(
            CourseMaterial.batch_id == batch_id,
            CourseMaterial.faculty_id == faculty_id,
        )
        .order_by(CourseMaterial.created_at.desc())
        .all()
    )
