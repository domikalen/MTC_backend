from pydantic import BaseModel, ConfigDict
from typing import Optional
from core.models.form_builder import FieldType
from .chemistry import ChemistryElementRead

class OptionItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    value: str
    label: str
    is_active: bool
    sort_order: int

class OptionListCreate(BaseModel):
    code: str
    title: Optional[str] = None

class OptionListRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    title: Optional[str] = None
    items: list[OptionItemRead] = []

class OptionItemCreate(BaseModel):
    value: str
    label: str
    is_active: bool = True
    sort_order: int = 0

class FormCreate(BaseModel):
    name: str

class FormRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    is_active: bool

class FormVersionCreate(BaseModel):
    note: Optional[str] = None

class FormVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    version_num: int
    is_active: bool
    note: Optional[str] = None

class FieldCreate(BaseModel):
    code: str
    title: Optional[str] = None
    description: Optional[str] = None

class FieldRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    title: Optional[str] = None
    description: Optional[str] = None

class FieldVersionCreate(BaseModel):
    field_code: str
    label: str
    type: FieldType
    required: bool = False
    order: int = 0
    option_list_code: Optional[str] = None
    unit_hint: Optional[str] = None
    unit_option_list_code: Optional[str] = None
    model_config = ConfigDict(
        use_enum_values=True
    )

class FieldVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    type: FieldType
    required: bool
    order: int
    unit_hint: Optional[str] = None
    field: FieldRead
    option_list: OptionListRead | None = None
    unit_option_list: OptionListRead | None = None
    chemistry_elements: list[ChemistryElementRead] | None = None


class FormVersionDefinitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    form_version: FormVersionRead
    fields: list[FieldVersionRead]
