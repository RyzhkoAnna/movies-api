from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import MovieRecord

app = FastAPI(
    title="Movies API",
    description="Watchlist service: keep track of movies to watch and rate them.",
    version="1.0.0",
)

router = APIRouter(prefix="/api/movies", tags=["movies"])

SessionDep = Annotated[Session, Depends(get_session)]


class MovieIn(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Interstellar"])
    year: int = Field(ge=1888, le=2100, examples=[2014])
    genre: str | None = Field(default=None, max_length=50, examples=["sci-fi"])
    rating: float | None = Field(default=None, ge=0, le=10, examples=[9.0])
    watched: bool = False


class Movie(MovieIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


def find_movie(session: Session, movie_id: int) -> MovieRecord:
    record = session.get(MovieRecord, movie_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Movie not found")
    return record


NOT_FOUND = {404: {"description": "Movie not found"}}


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("")
def list_movies(session: SessionDep) -> list[Movie]:
    """Return all movies in the watchlist."""
    records = session.scalars(select(MovieRecord).order_by(MovieRecord.id))
    return [Movie.model_validate(record) for record in records]


@router.get("/{movie_id}", responses=NOT_FOUND)
def get_movie(movie_id: int, session: SessionDep) -> Movie:
    """Return a single movie by id."""
    return Movie.model_validate(find_movie(session, movie_id))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_movie(data: MovieIn, session: SessionDep) -> Movie:
    """Add a movie to the watchlist."""
    record = MovieRecord(**data.model_dump())
    session.add(record)
    session.commit()
    return Movie.model_validate(record)


@router.put("/{movie_id}", responses=NOT_FOUND)
def update_movie(movie_id: int, data: MovieIn, session: SessionDep) -> Movie:
    """Replace all fields of an existing movie."""
    record = find_movie(session, movie_id)
    for field, value in data.model_dump().items():
        setattr(record, field, value)
    session.commit()
    return Movie.model_validate(record)


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_movie(movie_id: int, session: SessionDep) -> None:
    """Remove a movie from the watchlist."""
    session.delete(find_movie(session, movie_id))
    session.commit()


app.include_router(router)