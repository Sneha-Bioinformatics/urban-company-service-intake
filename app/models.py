
from datetime import datetime

from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ServiceRequest(Base):

    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    customer_id: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    pin_code: Mapped[str] = mapped_column(
        String(6),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="open",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    category: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
        default=None
    )

    priority: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        default=None
    )

    draft_reply: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
        default=None
    )
