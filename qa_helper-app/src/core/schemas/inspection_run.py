from __future__ import annotations

from enum import StrEnum
from typing import Optional, List, Dict
from pydantic import BaseModel, Field


class InspectionStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"


class ViolationCode(StrEnum):
    OUT_OF_RANGE = "out_of_range"
    NOT_IN_ALLOWED_VALUES = "not_allowed"
    REQUIRED_MISSING = "required_missing"
    OK = "ok"

class ChemistryElementInput(BaseModel):
    element_symbol: str = Field(description="Химический символ, например 'C', 'Mn'")
    value: Optional[float] = Field(default=None, description="Измеренное значение (число)")
    unit: Optional[str] = Field(default=None, description="Единица измерения (например, '%', 'ppm')")


class ChemistryFieldInput(BaseModel):
    field_version_id: int = Field(description="ID версии поля (FieldVersion) типа CHEMISTRY")
    elements: List[ChemistryElementInput] = Field(default_factory=list, description="Список введённых элементов")


class InspectionInput(BaseModel):
    field_values: Dict[int, object] = Field(
        default_factory=dict,
        description="Значения НЕ химических полей по field_version_id"
    )
    chemistry_values: List[ChemistryFieldInput] = Field(
        default_factory=list,
        description="Значения химических полей (по field_version_id) со списком элементов"
    )


class RuleCheckExpectation(BaseModel):
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: Optional[str] = None
    allowed_values: Optional[List[str]] = None


class RuleCheckFact(BaseModel):
    value: Optional[object] = None
    element_symbol: Optional[str] = None
    unit: Optional[str] = None


class RuleCheckResult(BaseModel):
    rule_id: int
    field_version_id: int

    element_symbol: Optional[str] = None

    code: ViolationCode
    severity: str
    message: Optional[str] = None

    expected: Optional[RuleCheckExpectation] = None
    fact: Optional[RuleCheckFact] = None


class InspectionReport(BaseModel):
    status: InspectionStatus
    errors: List[RuleCheckResult] = []
    warnings: List[RuleCheckResult] = []

    total_rules: Optional[int] = None
    checked_rules: Optional[int] = None
