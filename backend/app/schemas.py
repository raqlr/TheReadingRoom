from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(min_length=1, max_length=240)
    genre: str = "Fiction"
    isbn: str | None = None
    page_count: int | None = Field(default=None, ge=1)
    cover_url: str | None = None
    status: str = "to-read"
    started_on: date | None = None
    finished_on: date | None = None
    current_page: int = Field(default=0, ge=0)

class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    author: str | None = Field(default=None, min_length=1, max_length=240)
    genre: str | None = None
    isbn: str | None = None
    page_count: int | None = Field(default=None, ge=1)
    cover_url: str | None = None

class SessionCreate(BaseModel):
    status: str = "reading"
    started_on: date | None = None
    finished_on: date | None = None
    current_page: int = Field(default=0, ge=0)

class ReviewUpsert(BaseModel):
    rating: float = Field(ge=0, le=5)
    body: str = ""

class QuoteCreate(BaseModel):
    passage: str = Field(min_length=1)
    page_number: int | None = Field(default=None, ge=1)

class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""

class BookOut(ORMModel):
    id: int
    title: str
    author: str
    genre: str
    isbn: str | None
    page_count: int | None
    cover_url: str | None
    created_at: datetime

class SessionOut(ORMModel):
    id: int
    book_id: int
    status: str
    started_on: date | None
    finished_on: date | None
    current_page: int
    created_at: datetime

class ReviewOut(ORMModel):
    id: int
    book_id: int
    rating: float
    body: str
    updated_at: datetime

class QuoteOut(ORMModel):
    id: int
    book_id: int
    passage: str
    page_number: int | None

class CollectionOut(ORMModel):
    id: int
    name: str
    description: str
    created_at: datetime

class BookDetail(BookOut):
    sessions: list[SessionOut]
    reviews: list[ReviewOut]
    quotes: list[QuoteOut]

class GoodreadsBookImport(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(min_length=1, max_length=240)
    isbn: str | None = None
    page_count: int | None = Field(default=None, ge=1)
    rating: float = Field(default=0, ge=0, le=5)
    review: str = ""
    status: str = "to-read"
    date_read: date | None = None
    date_added: date | None = None

class GoodreadsImportRequest(BaseModel):
    books: list[GoodreadsBookImport] = Field(min_length=1, max_length=5000)

class GoodreadsImportResult(BaseModel):
    imported: int
    updated: int
    skipped: int
