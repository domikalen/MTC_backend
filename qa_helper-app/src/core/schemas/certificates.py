from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class CertificateChemRangeBase(BaseModel):
    element_symbol: str
    min_percent: Optional[float] = None
    max_percent: Optional[float] = None


class CertificateChemRangeCreate(CertificateChemRangeBase):
    pass


class CertificateChemRangeRead(CertificateChemRangeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class CertificateHeatTreatmentRangeBase(BaseModel):
    """
    Heat treatment range for a certificate.

    condition_type: one of
      - Normalised
      - Quenched
      - Tempered
      - Solution
      - Annealed
      - Stress relieved
    """

    condition_type: str
    temp_min: Optional[float] = None
    temp_max: Optional[float] = None
    temp_unit: Optional[str] = None  # e.g. "C" or "F"


class CertificateHeatTreatmentRangeCreate(CertificateHeatTreatmentRangeBase):
    pass


class CertificateHeatTreatmentRangeRead(CertificateHeatTreatmentRangeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class CertificateBase(BaseModel):
    """
    Base fields shared by create and read models.
    """

    # In the UI this will be used as "Certificate number"
    name: str

    description: Optional[str] = None
    is_active: bool = True

    material_type_expected: Optional[str] = None
    element_description_expected: Optional[str] = None
    heat_number_expected: Optional[str] = None
    serial_number_expected: Optional[str] = None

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

    # If True, CE (carbon equivalent) must be calculated and validated
    ce_required: bool = False


class CertificateCreate(CertificateBase):
    """
    Input model for creating a certificate template.
    """

    chem_ranges: List[CertificateChemRangeCreate] = []
    heat_treatment_ranges: List[CertificateHeatTreatmentRangeCreate] = []


class CertificateUpdate(BaseModel):
    """
    Input model for updating a certificate template.

    All fields are optional; only provided values will be updated.
    """

    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

    material_type_expected: Optional[str] = None
    element_description_expected: Optional[str] = None
    heat_number_expected: Optional[str] = None
    serial_number_expected: Optional[str] = None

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
    """
    Output model for certificate template.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by_id: Optional[int] = None
    created_by_username: Optional[str] = None
    created_at: datetime

    chem_ranges: List[CertificateChemRangeRead] = []
    heat_treatment_ranges: List[CertificateHeatTreatmentRangeRead] = []
