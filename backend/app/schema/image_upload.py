import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ImageUploadCreate(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    size: int = Field(gt=0)
    url: str = Field(min_length=1, max_length=2048)


class ImageUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    size: int
    url: str
    created_at: datetime
    updated_at: datetime


ImageUploadSchema = ImageUploadResponse