from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from core.models.inspection import InspectionRuleType, InspectionSeverity


class InspectionRuleCreate(BaseModel):
    """
    Input model for creating a new inspection rule.
    """

    field_version_id: int
    rule_type: InspectionRuleType
    severity: InspectionSeverity = InspectionSeverity.ERROR

    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: Optional[str] = None

    allowed_values: Optional[List[str]] = None

    element_symbol: Optional[str] = None

    # Message is required because DB column is NOT NULL
    message: str


class InspectionRuleRead(BaseModel):
    """
    Output model for inspection rule.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    inspection_book_id: int
    field_version_id: int
    rule_type: InspectionRuleType
    severity: InspectionSeverity

    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: Optional[str] = None

    allowed_values: Optional[List[str]] = None

    element_symbol: Optional[str] = None
    message: str


class InspectionBookCreate(BaseModel):
    """
    Input model for creating an inspection book.
    `created_by_id` and `created_at` are set on the server side.
    """

    form_version_id: int
    name: str
    description: Optional[str] = None
    is_active: bool = True


class InspectionBookRead(BaseModel):
    """
    Output model for inspection book.

    Includes audit fields so the UI can show
    who created the book and when.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    form_version_id: int
    name: str
    description: Optional[str] = None
    is_active: bool

    created_by_id: Optional[int] = None
    created_at: datetime
