from __future__ import annotations

from enum import StrEnum
from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    ForeignKey,
    Enum as SAEnum,
    Numeric,
    DateTime,
    func,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
import sqlalchemy as sa

from .base import Base


# IMPORTANT:
# Values are UPPERCASE to match existing PostgreSQL enums:
#   inspection_rule_type: ('NUMBER_RANGE', 'ENUM_ALLOWED', 'REQUIRED', ...)
#   inspection_severity:  ('ERROR', 'WARN')
class InspectionRuleType(StrEnum):
    """Type of inspection rule (how to validate a value)."""

    NUMBER_RANGE = "NUMBER_RANGE"
    ENUM_ALLOWED = "ENUM_ALLOWED"
    REQUIRED = "REQUIRED"
    CHEMISTRY_RANGE = "CHEMISTRY_RANGE"


class InspectionSeverity(StrEnum):
    """Severity of a violation."""

    ERROR = "ERROR"
    WARN = "WARN"


class InspectionBook(Base):
    """Set of rules for one form version (inspection book)."""

    __tablename__ = "inspection_books"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    form_version_id: Mapped[int] = mapped_column(
        ForeignKey("form_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Who created this book (admin or senior inspector)
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    form_version: Mapped["FormVersion"] = relationship("FormVersion")

    # Match User.created_inspection_books (back_populates="created_inspection_books")
    creator: Mapped["User | None"] = relationship(
        "User",
        back_populates="created_inspection_books",
    )

    rules: Mapped[list["InspectionRule"]] = relationship(
        back_populates="inspection_book",
        cascade="all, delete-orphan",
    )

    # Optional: list of performed inspections for this book
    inspection_runs: Mapped[list["InspectionRun"]] = relationship(
        "InspectionRun",
        back_populates="inspection_book",
        cascade="all, delete-orphan",
    )


class InspectionRule(Base):
    """Single validation rule inside an inspection book."""

    __tablename__ = "inspection_rules"

    id: Mapped[int] = mapped_column(primary_key=True)

    inspection_book_id: Mapped[int] = mapped_column(
        ForeignKey("inspection_books.id", ondelete="CASCADE"),
        nullable=False,
    )
    field_version_id: Mapped[int] = mapped_column(
        ForeignKey("field_versions.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Enum type name *and* values must match existing DB enum
    rule_type: Mapped[InspectionRuleType] = mapped_column(
        SAEnum(InspectionRuleType, name="inspection_rule_type"),
        nullable=False,
    )

    severity: Mapped[InspectionSeverity] = mapped_column(
        SAEnum(InspectionSeverity, name="inspection_severity"),
        nullable=False,
    )

    message: Mapped[str] = mapped_column(String(255), nullable=False)

    # Numeric range
    min_value: Mapped[Numeric | None] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )
    max_value: Mapped[Numeric | None] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )
    unit: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # For enum/text allowed values
    allowed_values: Mapped[list[str] | None] = mapped_column(
        sa.ARRAY(String(255)),
        nullable=True,
    )

    # For chemistry: which element is checked (C, Mn, S, ...)
    element_symbol: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    # Relationships
    inspection_book: Mapped["InspectionBook"] = relationship(
        back_populates="rules",
    )
    field_version: Mapped["FieldVersion"] = relationship("FieldVersion")


class InspectionRun(Base):
    """
    Single inspection execution (history of checks for one certificate).

    Stores:
    - which book and form version were used,
    - who performed the inspection,
    - when it happened,
    - overall status,
    - full structured result payload,
    - heat_number / material_type for fast search and hints.
    """

    __tablename__ = "inspection_runs"

    id: Mapped[int] = mapped_column(primary_key=True)

    form_version_id: Mapped[int] = mapped_column(
        ForeignKey("form_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    inspection_book_id: Mapped[int] = mapped_column(
        ForeignKey("inspection_books.id", ondelete="CASCADE"),
        nullable=False,
    )
    inspector_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # For now keep status as plain string (matches migration).
    # Values usually come from core.schemas.inspection_run.InspectionStatus.
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Full JSON report (errors, warnings, etc.)
    result_data: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Fields for quick filtering and "similar inspections" hints
    heat_number: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    material_type: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    # Relationships
    form_version: Mapped["FormVersion"] = relationship("FormVersion")
    inspection_book: Mapped["InspectionBook"] = relationship(
        back_populates="inspection_runs",
    )
    inspector: Mapped["User | None"] = relationship(
        "User",
        back_populates="inspection_runs",
    )
