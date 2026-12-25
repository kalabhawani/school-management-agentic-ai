
import re
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import (
    COURSE_MATERIAL_MAX_FILE_SIZE,
    COURSE_MATERIAL_STORAGE_DIR,
)
from app.database.models import (
    CourseBatch,
    CourseMaterial,
    CourseMaterialStatus,
)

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
    title: str | None = None,
    description: str | None = None,
) -> CourseMaterial:
    batch = _get_owned_batch(
        db,
        batch_id,
        faculty_id,
    )

    if len(content) > COURSE_MATERIAL_MAX_FILE_SIZE:
        raise ValueError("Uploaded file exceeds the maximum size")

    safe_filename = _sanitize_filename(filename)
    extension = Path(safe_filename).suffix.lower()

    _validate_file_signature(extension, content)

    material_title = (title or "").strip()

    if not material_title:
        material_title = Path(safe_filename).stem

    material_title = material_title[:200]

    clean_description = (description or "").strip() or None

    storage_root = COURSE_MATERIAL_STORAGE_DIR.resolve()
    storage_key = f"{batch.id}/{uuid.uuid4().hex}{extension}"

    target_path = (storage_root / storage_key).resolve()

    if storage_root not in target_path.parents:
        raise ValueError("Invalid storage location")

    target_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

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

    try:
        with target_path.open("xb") as destination:
            destination.write(content)

        db.add(material)
        db.commit()
        db.refresh(material)

    except Exception:
        db.rollback()
        target_path.unlink(missing_ok=True)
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
