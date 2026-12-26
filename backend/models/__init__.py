"""One row per completed simulation. Never pass a request or live delivery to save()."""

from sqlalchemy import String, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Simulation(Base):
    __tablename__ = "kx_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created: Mapped[str] = mapped_column(String(40), index=True)
    method: Mapped[str] = mapped_column(String(16))
    scenario: Mapped[str] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(16))
    record: Mapped[dict] = mapped_column(JSON)
