from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentUploadResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    status: str
    filename: str
    content_type: str
    size_bytes: int
    created_at: datetime
