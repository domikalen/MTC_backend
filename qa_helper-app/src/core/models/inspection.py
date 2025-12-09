from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Optional, List

from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    ForeignKey,
    Numeric,
    DateTime,
    func,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class InspectionStatusEnum(StrEnum):
    """Status of a stored inspection run."""

    PASSED = "PASSED"
    FAILED = "FAILED"


class Certificate(Base):
    """Certificate template with expected values and allowed ranges."""

    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(primary_key=True)

    # In the UI this is used as "certificate number"
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Expected exact values
    material_type_expected: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    element_description_expected: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    heat_number_expected: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    serial_number_expected: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    # Ranges and units for dimensions and properties
    size_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    size_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    size_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    length_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    length_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    length_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    width_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    width_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    width_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    weight_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    weight_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    weight_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    tensile_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    tensile_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    tensile_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    yield_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    yield_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    yield_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    elongation_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    elongation_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )

    charpy_energy_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    charpy_energy_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )

    charpy_temp_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    charpy_temp_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    charpy_temp_unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    hardness_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    hardness_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    hardness_scale: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )

    hic_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    hic_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )

    nace_required: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
    )

    # If True, CE (carbon equivalent) checks should be performed
    ce_required: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # Relationships

    chem_ranges: Mapped[List["CertificateChemRange"]] = relationship(
        back_populates="certificate",
        cascade="all, delete-orphan",
    )

    heat_treatment_ranges: Mapped[List["CertificateHeatTreatmentRange"]] = (
        relationship(
            back_populates="certificate",
            cascade="all, delete-orphan",
        )
    )

    inspection_runs: Mapped[List["InspectionRun"]] = relationship(
        back_populates="certificate",
        cascade="all, delete-orphan",
    )

    creator: Mapped["User | None"] = relationship(
        "User",
        back_populates="created_certificates",
    )


class CertificateChemRange(Base):
    """Allowed chemistry range for a single element in a certificate."""

    __tablename__ = "certificate_chem_ranges"

    id: Mapped[int] = mapped_column(primary_key=True)

    certificate_id: Mapped[int] = mapped_column(
        ForeignKey("certificates.id", ondelete="CASCADE"),
        nullable=False,
    )
    element_symbol: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
    )
    min_percent: Mapped[Optional[float]] = mapped_column(
        Numeric(8, 4),
        nullable=True,
    )
    max_percent: Mapped[Optional[float]] = mapped_column(
        Numeric(8, 4),
        nullable=True,
    )

    certificate: Mapped["Certificate"] = relationship(
        back_populates="chem_ranges",
    )


class CertificateHeatTreatmentRange(Base):
    """Allowed temperature range for a heat treatment condition."""

    __tablename__ = "certificate_heat_treatment_ranges"

    id: Mapped[int] = mapped_column(primary_key=True)

    certificate_id: Mapped[int] = mapped_column(
        ForeignKey("certificates.id", ondelete="CASCADE"),
        nullable=False,
    )

    # One of: Normalised, Quenched, Tempered, Solution, Annealed, Stress relieved
    condition_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    temp_min: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    temp_max: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    temp_unit: Mapped[Optional[str]] = mapped_column(
        String(16),
        nullable=True,
    )

    certificate: Mapped["Certificate"] = relationship(
        back_populates="heat_treatment_ranges",
    )


class InspectionRun(Base):
    """Single inspection execution (history of checks for one certificate)."""

    __tablename__ = "inspection_runs"

    id: Mapped[int] = mapped_column(primary_key=True)

    certificate_id: Mapped[int] = mapped_column(
        ForeignKey("certificates.id", ondelete="CASCADE"),
        nullable=False,
    )
    inspector_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Full JSON payload: {"input": {...}, "report": {...}}
    result_data: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    heat_number: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )
    material_type: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )

    certificate: Mapped["Certificate"] = relationship(
        back_populates="inspection_runs",
    )
    inspector: Mapped["User | None"] = relationship(
        "User",
        back_populates="inspection_runs",
    )
