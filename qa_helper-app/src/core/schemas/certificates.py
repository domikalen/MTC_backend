# core/schemas/certificates.py
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, constr


# ---------- Nested chemistry ranges ----------


class CertificateChemRangeBase(BaseModel):
    element_symbol: constr(strip_whitespace=True, min_length=1, max_length=16)
    min_percent: Optional[float] = Field(
        default=None,
        description="Minimum allowed percentage for this element.",
    )
    max_percent: Optional[float] = Field(
        default=None,
        description="Maximum allowed percentage for this element.",
    )


class CertificateChemRangeCreate(CertificateChemRangeBase):
    """Input model for creating or updating chemistry ranges."""


class CertificateChemRangeRead(CertificateChemRangeBase):
    id: int

    class Config:
        from_attributes = True


# ---------- Nested heat treatment ranges ----------


class CertificateHeatTreatmentRangeBase(BaseModel):
    condition_type: constr(strip_whitespace=True, min_length=1, max_length=64)
    temp_min: Optional[float] = Field(
        default=None,
        description="Minimum allowed temperature for this condition.",
    )
    temp_max: Optional[float] = Field(
        default=None,
        description="Maximum allowed temperature for this condition.",
    )
    temp_unit: Optional[constr(strip_whitespace=True, min_length=1, max_length=8)] = (
        Field(
            default="C",
            description="Temperature unit, e.g. C or F.",
        )
    )


class CertificateHeatTreatmentRangeCreate(CertificateHeatTreatmentRangeBase):
    """Input model for creating or updating heat treatment ranges."""


class CertificateHeatTreatmentRangeRead(CertificateHeatTreatmentRangeBase):
    id: int

    class Config:
        from_attributes = True


# ---------- Certificate base models ----------


class CertificateBase(BaseModel):
    # We use material_type_expected as primary business identifier.
    material_type_expected: constr(
        strip_whitespace=True, min_length=1, max_length=255
    ) = Field(
        ...,
        description="Material type that this requirement is written for.",
    )

    description: Optional[str] = Field(
        default=None,
        description="Optional internal description for this requirement.",
    )

    is_active: bool = Field(
        default=True,
        description="Controls whether this requirement can be used for inspections.",
    )

    # Geometry ranges
    size_min: Optional[float] = None
    size_max: Optional[float] = None
    size_unit: Optional[str] = "DN"

    length_min: Optional[float] = None
    length_max: Optional[float] = None
    length_unit: Optional[str] = "m"

    width_min: Optional[float] = None
    width_max: Optional[float] = None
    width_unit: Optional[str] = "mm"

    weight_min: Optional[float] = None
    weight_max: Optional[float] = None
    weight_unit: Optional[str] = "kg"

    # Mechanical ranges
    tensile_min: Optional[float] = None
    tensile_max: Optional[float] = None
    tensile_unit: Optional[str] = "MPa"

    yield_min: Optional[float] = None
    yield_max: Optional[float] = None
    yield_unit: Optional[str] = "MPa"

    elongation_min: Optional[float] = None
    elongation_max: Optional[float] = None

    charpy_energy_min: Optional[float] = None
    charpy_energy_max: Optional[float] = None

    charpy_temp_min: Optional[float] = None
    charpy_temp_max: Optional[float] = None
    charpy_temp_unit: Optional[str] = "C"

    hardness_min: Optional[float] = None
    hardness_max: Optional[float] = None
    hardness_scale: Optional[str] = "HB"

    hic_min: Optional[float] = None
    hic_max: Optional[float] = None

    nace_required: Optional[bool] = False
    ce_required: Optional[bool] = False


class CertificateCreate(CertificateBase):
    """Input model when creating a certificate template."""

    chem_ranges: Optional[List[CertificateChemRangeCreate]] = None
    heat_treatment_ranges: Optional[List[CertificateHeatTreatmentRangeCreate]] = None


class CertificateUpdate(BaseModel):
    """
    Partial update for certificate template.

    All fields are optional and will be applied only if provided.
    """

    material_type_expected: Optional[
        constr(strip_whitespace=True, min_length=1, max_length=255)
    ] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

    size_min: Optional[float] = None
    size_max: Optional[float] = None
    size_unit: Optional[str] = None

    length_min: Optional[float] = None
    length_max: Optional[float] = None
    length_unit: Optional[str] = None

    width_min: Optional[float] = None
    width_max: Optional[float] = None
    width_unit: Optional[str] = None

    weight_min: Optional[float] = None
    weight_max: Optional[float] = None
    weight_unit: Optional[str] = None

    tensile_min: Optional[float] = None
    tensile_max: Optional[float] = None
    tensile_unit: Optional[str] = None

    yield_min: Optional[float] = None
    yield_max: Optional[float] = None
    yield_unit: Optional[str] = None

    elongation_min: Optional[float] = None
    elongation_max: Optional[float] = None

    charpy_energy_min: Optional[float] = None
    charpy_energy_max: Optional[float] = None

    charpy_temp_min: Optional[float] = None
    charpy_temp_max: Optional[float] = None
    charpy_temp_unit: Optional[str] = None

    hardness_min: Optional[float] = None
    hardness_max: Optional[float] = None
    hardness_scale: Optional[str] = None

    hic_min: Optional[float] = None
    hic_max: Optional[float] = None

    nace_required: Optional[bool] = None
    ce_required: Optional[bool] = None

    chem_ranges: Optional[List[CertificateChemRangeCreate]] = None
    heat_treatment_ranges: Optional[List[CertificateHeatTreatmentRangeCreate]] = None


class CertificateRead(CertificateBase):
    """Model returned to the client."""

    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    created_by_id: Optional[int] = None
    created_by_username: Optional[str] = None

    # We keep `name` only for backward compatibility / internal debugging.
    # It is not required and not used in the UI anymore.
    name: Optional[str] = None

    chem_ranges: List[CertificateChemRangeRead] = []
    heat_treatment_ranges: List[CertificateHeatTreatmentRangeRead] = []

    class Config:
        from_attributes = True
