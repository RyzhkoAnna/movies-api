from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class MovieRecord(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    year: Mapped[int]
    genre: Mapped[str | None] = mapped_column(String(50))
    rating: Mapped[float | None]
    watched: Mapped[bool] = mapped_column(default=False)