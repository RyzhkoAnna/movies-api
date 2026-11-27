from fastapi import APIRouter, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="Movies API",
    description="Watchlist service: keep track of movies to watch and rate them.",
    version="1.0.0",
)

router = APIRouter(prefix="/api/movies", tags=["movies"])


class MovieIn(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Interstellar"])
    year: int = Field(ge=1888, le=2100, examples=[2014])
    genre: str | None = Field(default=None, max_length=50, examples=["sci-fi"])
    rating: float | None = Field(default=None, ge=0, le=10, examples=[9.0])
    watched: bool = False


class Movie(MovieIn):
    id: int


# in-memory storage, no database for now
movies: dict[int, Movie] = {}
next_id = 1


def reset_storage() -> None:
    global next_id
    movies.clear()
    next_id = 1


def find_movie(movie_id: int) -> Movie:
    movie = movies.get(movie_id)
    if movie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Movie not found")
    return movie


NOT_FOUND = {404: {"description": "Movie not found"}}


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("")
def list_movies() -> list[Movie]:
    """Return all movies in the watchlist."""
    return list(movies.values())


@router.get("/{movie_id}", responses=NOT_FOUND)
def get_movie(movie_id: int) -> Movie:
    """Return a single movie by id."""
    return find_movie(movie_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_movie(data: MovieIn) -> Movie:
    """Add a movie to the watchlist."""
    global next_id
    movie = Movie(id=next_id, **data.model_dump())
    movies[movie.id] = movie
    next_id += 1
    return movie


@router.put("/{movie_id}", responses=NOT_FOUND)
def update_movie(movie_id: int, data: MovieIn) -> Movie:
    """Replace all fields of an existing movie."""
    find_movie(movie_id)
    movie = Movie(id=movie_id, **data.model_dump())
    movies[movie_id] = movie
    return movie


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_movie(movie_id: int) -> None:
    """Remove a movie from the watchlist."""
    find_movie(movie_id)
    del movies[movie_id]


app.include_router(router)