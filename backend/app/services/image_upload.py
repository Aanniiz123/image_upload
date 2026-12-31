import mimetypes
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.image_upload import ImageUpload


UPLOAD_DIRECTORY = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)
MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
}


async def save_image(
    db: AsyncSession, upload: UploadFile, owner_id: str
) -> ImageUpload:
    if upload.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG, PNG, GIF, and WebP images are allowed",
        )

    upload_id = uuid.uuid4()
    extension = mimetypes.guess_extension(upload.content_type) or ".img"
    if upload.filename:
        suffix = Path(upload.filename).suffix.lower()
        if suffix:
            extension = suffix
    storage_name = f"{upload_id}{extension}"
    storage_path = UPLOAD_DIRECTORY / storage_name

    size = 0
    try:
        with storage_path.open("wb") as destination:
            while chunk := await upload.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_IMAGE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Image exceeds the 10 MB upload limit",
                    )
                destination.write(chunk)
    except HTTPException:
        storage_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        storage_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save the uploaded image",
        ) from exc

    if size == 0:
        storage_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded image is empty",
        )

    image = ImageUpload(
        id=upload_id,
        filename=upload.filename or storage_name,
        size=size,
        url=f"/images/{upload_id}/file",
        owner_id=owner_id,
    )
    db.add(image)
    await db.commit()
    await db.refresh(image)
    return image


async def get_image(
    db: AsyncSession, image_id: uuid.UUID, owner_id: str
) -> ImageUpload:
    result = await db.execute(
        select(ImageUpload).where(
            ImageUpload.id == image_id,
            ImageUpload.owner_id == owner_id,
        )
    )
    image = result.scalar_one_or_none()
    if image is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found",
        )
    return image


async def list_images(db: AsyncSession, owner_id: str) -> list[ImageUpload]:
    result = await db.execute(
        select(ImageUpload)
        .where(ImageUpload.owner_id == owner_id)
        .order_by(ImageUpload.created_at.desc())
    )
    return list(result.scalars().all())


def get_image_path(image: ImageUpload) -> Path:
    matches = list(UPLOAD_DIRECTORY.glob(f"{image.id}.*"))
    if len(matches) != 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image file not found",
        )
    return matches[0]


async def delete_image(db: AsyncSession, image: ImageUpload) -> None:
    path = get_image_path(image)
    await db.delete(image)
    await db.commit()
    path.unlink(missing_ok=True)