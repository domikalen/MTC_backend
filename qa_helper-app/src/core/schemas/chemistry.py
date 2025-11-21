from typing import Optional

from pydantic import BaseModel, ConfigDict


class ChemistryElementCreate(BaseModel):
    """
    Input model for creating or updating a chemistry element configuration.
    """

    element_symbol: str
    value: Optional[float] = None
    unit: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None


class ChemistryElementRead(ChemistryElementCreate):
    """
    Output model for chemistry element (read from DB).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int