from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, List, Optional

from pydantic import BaseModel, Field, ConfigDict


class InspectionStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class ViolationCode(StrEnum):
    OK = "ok"
    REQUIRED_MISSING = "required_missing"
    NOT_EQUAL = "not_equal"
    OUT_OF_RANGE = "out_of_range"


class ChemistryElementInput(BaseModel):
    element_symbol: str = Field(
        ...,
        description="Chemical symbol, for example 'C', 'Mn', 'V'",
    )
    value: float = Field(
        ...,
        description="Measured value in percent",
    )
    unit: str = Field(
        default="%",
        description="Unit of chemistry value, default '%'",
    )


class HeatTreatmentConditionInput(BaseModel):
    condition_type: str = Field(
        ...,
        description=(
            "Heat treatment condition type. "
            "Expected values: Normalised, Quenched, Tempered, "
            "Solution, Annealed, Stress relieved"
        ),
    )
    temperature_value: Optional[float] = Field(
        default=None,
        description="Measured temperature value",
    )
    temp_unit: Optional[str] = Field(
        default=None,
        description="Temperature unit, for example 'C' or 'F'",
    )


class InspectionInput(BaseModel):
    """
    Fixed questionnaire that inspector fills for each certificate check.
    """

    # 1. Material old/new
    material_old_new: str = Field(
        ...,
        description="Material source: 'New Purchase' or 'In stock'",
    )

    # 2. Purchase order / contract / request number
    purchase_order: str = Field(
        ...,
        description="Purchase order / contract / request number",
    )

    # 3. Company item code
    company_item: str = Field(
        ...,
        description="Internal company item code",
    )

    # 4. Supplier name
    supplier_name: str

    # 5. Manufacturer name
    manufacturer_name: str

    # 6. Material origin (country)
    material_origin: str

    # 7. Certificate type (3.1 / 3.2)
    certificate_type: str

    # 8. Certificate number
    certificate_number: str

    # 9. Certificate for raw/final
    certificate_for_raw: str = Field(
        ...,
        description="Either 'raw' or 'final'",
    )

    # 10. Standard (ASTM / ISO / etc.)
    standard: str

    # 11. Company specification
    company_specification: str

    # 12. Material type
    material_type: str

    # 13. Element description (part / material name)
    element_description: str

    # 14. Heat number
    heat_number: str

    # 15. Serial number
    serial_number: str

    # 16. Size
    size_value: Optional[float] = Field(
        default=None,
        description="Nominal size value",
    )
    size_unit: Optional[str] = Field(
        default=None,
        description="Size unit, e.g. 'DN' or 'NPS'",
    )

    # 17. Length
    length_value: Optional[float] = None
    length_unit: Optional[str] = None

    # 18. Width
    width_value: Optional[float] = None
    width_unit: Optional[str] = None

    # 19. Weight
    weight_value: Optional[float] = None
    weight_unit: Optional[str] = None

    # 20. Tensile strength
    tensile_strength_value: Optional[float] = None
    tensile_strength_unit: Optional[str] = None

    # 21. Yield strength
    yield_strength_value: Optional[float] = None
    yield_strength_unit: Optional[str] = None

    # 22. Elongation (%)
    elongation_value: Optional[float] = None

    # 23. Charpy impact energy (J)
    charpy_impact_value: Optional[float] = None

    # 24. Charpy impact temperature
    charpy_impact_temp_value: Optional[float] = None
    charpy_impact_temp_unit: Optional[str] = None

    # 25. Hardness
    hardness_value: Optional[float] = None
    hardness_scale: Optional[str] = Field(
        default=None,
        description="Hardness scale, for example HB, HV, HR",
    )

    # 26. HIC test (%)
    hic_value: Optional[float] = None

    # 27. Chemistry analysis
    chem_analysis: List[ChemistryElementInput] = Field(
        default_factory=list,
        description="List of chemistry elements with measured values",
    )

    # 28. Heat treatment conditions
    heat_treatment_conditions: List[HeatTreatmentConditionInput] = Field(
        default_factory=list,
        description="List of heat treatment conditions with measured temperatures",
    )

    # 29. NACE (YES / NO)
    nace: Optional[str] = Field(
        default=None,
        description="NACE compliance: YES or NO",
    )

    # 30. Comment
    comment: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Inspector comment, up to 200 characters",
    )


class FieldCheckResult(BaseModel):
    """
    Result for a single field check.
    """

    field: str
    code: ViolationCode
    message: str
    expected: Optional[Any] = None
    actual: Optional[Any] = None


class InspectionReport(BaseModel):
    """
    Validation report returned to the frontend.
    """

    status: InspectionStatus
    errors: List[FieldCheckResult] = Field(default_factory=list)
    inspection_run_id: Optional[int] = None
    matched_certificate_id: Optional[int] = None
    matched_certificate_number: Optional[str] = None


class InspectionRunRead(BaseModel):
    """
    Read model for stored inspection runs (history).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    certificate_id: int
    inspector_id: Optional[int]
    created_at: datetime
    status: str
    result_data: dict
    heat_number: Optional[str]
    material_type: Optional[str]

    # extra convenience fields populated in the API layer
    inspector_username: Optional[str] = None
    certificate_number: Optional[str] = None
