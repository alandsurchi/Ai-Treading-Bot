from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentCreate(BaseModel):
    source_type: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=255)
    content: str
    summary: str | None = None
    file_path: str | None = None
    checksum: str | None = None
    tags: list[str] = Field(default_factory=list)
    meta: dict = Field(default_factory=dict)


class KnowledgeDocumentRead(KnowledgeDocumentCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class KnowledgeSearchQuery(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=8, ge=1, le=50)


class KnowledgeSearchResult(BaseModel):
    document_id: int
    chunk_id: int
    score: float
    title: str
    source_type: str
    snippet: str


class KnowledgeFolderIngestRequest(BaseModel):
    folder_path: str | None = None
    source_type: str = "knowledge_folder"
