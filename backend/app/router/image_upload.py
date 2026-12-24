import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schema.image_upload import ImageUploadResponse
from app.services.image_upload import (
    delete_image,
    get_image,
    get_image_path,
    list_images,
    save_image,
)


router = APIRouter(prefix="/images", tags=["images"])


@router.post("/upload", response_model=ImageUploadResponse, status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> ImageUploadResponse:
    return await save_image(db, file)


@router.get("", response_model=list[ImageUploadResponse])
async def get_images(db: AsyncSession = Depends(get_db)) -> list[ImageUploadResponse]:
    return await list_images(db)


@router.get("/{image_id}", response_model=ImageUploadResponse)
async def get_image_metadata(
    image_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ImageUploadResponse:
    return await get_image(db, image_id)


@router.get("/{image_id}/file")
async def get_image_file(
    image_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    image = await get_image(db, image_id)
    return FileResponse(
        get_image_path(image),
        filename=image.filename,
        media_type=None,
    )


@router.delete("/{image_id}", status_code=204)
async def remove_image(
    image_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    image = await get_image(db, image_id)
    await delete_image(db, image)