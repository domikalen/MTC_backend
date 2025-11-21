from sqlalchemy import ForeignKey, String, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class ChemistryElement(Base):
    """
    Single chemistry element configuration/value for a CHEMISTRY field version.
    """

    field_version_id: Mapped[int] = mapped_column(
        ForeignKey("field_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    element_symbol: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    value: Mapped[float | None] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )
    unit: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
    min_value: Mapped[float | None] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )
    max_value: Mapped[float | None] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )

    # Relationships
    field_version = relationship(
        "FieldVersion",
        back_populates="chemistry_elements",
    )