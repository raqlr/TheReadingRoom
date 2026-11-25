from datetime import date
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from .config import settings
from .database import get_db
from . import models, schemas

app = FastAPI(title="The Reading Room API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/books", response_model=list[schemas.BookDetail])
def list_books(status: str | None = None, q: str | None = Query(default=None, max_length=200), db: Session = Depends(get_db)):
    stmt = select(models.Book).options(selectinload(models.Book.sessions), selectinload(models.Book.reviews), selectinload(models.Book.quotes)).order_by(models.Book.created_at.desc())
    if q:
        term = f"%{q}%"
        stmt = stmt.where(models.Book.title.ilike(term) | models.Book.author.ilike(term) | models.Book.genre.ilike(term))
    books = db.scalars(stmt).unique().all()
    if status:
        books = [b for b in books if any(s.status == status for s in b.sessions)]
    return books

@app.post("/api/books", response_model=schemas.BookDetail, status_code=201)
def create_book(payload: schemas.BookCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    session = models.ReadingSession(status=data.pop("status"), started_on=data.pop("started_on"), finished_on=data.pop("finished_on"), current_page=data.pop("current_page"))
    book = models.Book(**data, sessions=[session])
    db.add(book)
    db.commit()
    db.refresh(book)
    return db.scalar(select(models.Book).where(models.Book.id == book.id).options(selectinload(models.Book.sessions), selectinload(models.Book.reviews), selectinload(models.Book.quotes)))

@app.get("/api/books/{book_id}", response_model=schemas.BookDetail)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.scalar(select(models.Book).where(models.Book.id == book_id).options(selectinload(models.Book.sessions), selectinload(models.Book.reviews), selectinload(models.Book.quotes)))
    if not book: raise HTTPException(404, "Book not found")
    return book

@app.patch("/api/books/{book_id}", response_model=schemas.BookOut)
def update_book(book_id: int, payload: schemas.BookUpdate, db: Session = Depends(get_db)):
    book = db.get(models.Book, book_id)
    if not book: raise HTTPException(404, "Book not found")
    for key, value in payload.model_dump(exclude_unset=True).items(): setattr(book, key, value)
    db.commit(); db.refresh(book); return book

@app.delete("/api/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    book = db.get(models.Book, book_id)
    if not book: raise HTTPException(404, "Book not found")
    db.delete(book); db.commit(); return Response(status_code=204)

@app.post("/api/books/{book_id}/sessions", response_model=schemas.SessionOut, status_code=201)
def add_session(book_id: int, payload: schemas.SessionCreate, db: Session = Depends(get_db)):
    if not db.get(models.Book, book_id): raise HTTPException(404, "Book not found")
    session = models.ReadingSession(book_id=book_id, **payload.model_dump()); db.add(session); db.commit(); db.refresh(session); return session

@app.patch("/api/sessions/{session_id}", response_model=schemas.SessionOut)
def update_session(session_id: int, payload: schemas.SessionCreate, db: Session = Depends(get_db)):
    session = db.get(models.ReadingSession, session_id)
    if not session: raise HTTPException(404, "Reading session not found")
    for key, value in payload.model_dump(exclude_unset=True).items(): setattr(session, key, value)
    db.commit(); db.refresh(session); return session

@app.put("/api/books/{book_id}/review", response_model=schemas.ReviewOut)
def upsert_review(book_id: int, payload: schemas.ReviewUpsert, db: Session = Depends(get_db)):
    if not db.get(models.Book, book_id): raise HTTPException(404, "Book not found")
    review = db.scalar(select(models.Review).where(models.Review.book_id == book_id))
    if review is None: review = models.Review(book_id=book_id); db.add(review)
    review.rating = payload.rating; review.body = payload.body; db.commit(); db.refresh(review); return review

@app.post("/api/books/{book_id}/quotes", response_model=schemas.QuoteOut, status_code=201)
def add_quote(book_id: int, payload: schemas.QuoteCreate, db: Session = Depends(get_db)):
    if not db.get(models.Book, book_id): raise HTTPException(404, "Book not found")
    quote = models.Quote(book_id=book_id, **payload.model_dump()); db.add(quote); db.commit(); db.refresh(quote); return quote

@app.get("/api/collections", response_model=list[schemas.CollectionOut])
def list_collections(db: Session = Depends(get_db)):
    return db.scalars(select(models.Collection).order_by(models.Collection.name)).all()

@app.post("/api/collections", response_model=schemas.CollectionOut, status_code=201)
def create_collection(payload: schemas.CollectionCreate, db: Session = Depends(get_db)):
    collection = models.Collection(**payload.model_dump()); db.add(collection); db.commit(); db.refresh(collection); return collection

@app.post("/api/collections/{collection_id}/books/{book_id}", status_code=204)
def add_book_to_collection(collection_id: int, book_id: int, db: Session = Depends(get_db)):
    if not db.get(models.Collection, collection_id) or not db.get(models.Book, book_id): raise HTTPException(404, "Collection or book not found")
    if not db.get(models.CollectionBook, (collection_id, book_id)):
        db.add(models.CollectionBook(collection_id=collection_id, book_id=book_id)); db.commit()
    return Response(status_code=204)

@app.get("/api/insights/{year}")
def yearly_insights(year: int, db: Session = Depends(get_db)):
    rows = db.execute(select(func.extract("month", models.ReadingSession.finished_on), func.count(models.ReadingSession.id), func.coalesce(func.sum(models.Book.page_count), 0)).join(models.Book).where(models.ReadingSession.status == "read", func.extract("year", models.ReadingSession.finished_on) == year).group_by(func.extract("month", models.ReadingSession.finished_on))).all()
    monthly = [{"month": int(month), "books": count, "pages": pages} for month, count, pages in rows]
    return {"year": year, "books_finished": sum(x["books"] for x in monthly), "pages_read": sum(x["pages"] for x in monthly), "monthly": monthly}


@app.post("/api/import/goodreads", response_model=schemas.GoodreadsImportResult)
def import_goodreads(payload: schemas.GoodreadsImportRequest, db: Session = Depends(get_db)):
    imported = updated = skipped = 0
    try:
        for row in payload.books:
            title = row.title.strip()
            author = row.author.strip()
            if not title or not author:
                skipped += 1
                continue
            book = None
            if row.isbn:
                book = db.scalar(select(models.Book).where(models.Book.isbn == row.isbn))
            if book is None:
                book = db.scalar(select(models.Book).where(func.lower(models.Book.title) == title.lower(), func.lower(models.Book.author) == author.lower()))
            if book is None:
                book = models.Book(title=title, author=author, isbn=row.isbn, page_count=row.page_count)
                db.add(book)
                db.flush()
                session = models.ReadingSession(book_id=book.id, status=row.status, finished_on=row.date_read, started_on=row.date_added if row.status == "reading" else None, current_page=0)
                db.add(session)
                imported += 1
            else:
                if row.isbn and not book.isbn:
                    book.isbn = row.isbn
                if row.page_count and not book.page_count:
                    book.page_count = row.page_count
                session = db.scalar(select(models.ReadingSession).where(models.ReadingSession.book_id == book.id).order_by(models.ReadingSession.id.desc()))
                if session is None:
                    db.add(models.ReadingSession(book_id=book.id, status=row.status, finished_on=row.date_read, current_page=0))
                elif row.date_read and not session.finished_on:
                    session.status = "read"
                    session.finished_on = row.date_read
                updated += 1
            if row.rating > 0 or row.review.strip():
                review = db.scalar(select(models.Review).where(models.Review.book_id == book.id))
                if review is None:
                    db.add(models.Review(book_id=book.id, rating=row.rating, body=row.review.strip()))
                else:
                    if row.rating > 0:
                        review.rating = row.rating
                    if row.review.strip():
                        review.body = row.review.strip()
            db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"imported": imported, "updated": updated, "skipped": skipped}
