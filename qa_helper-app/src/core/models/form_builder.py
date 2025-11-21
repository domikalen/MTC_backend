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
    UniqueConstraint,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class FieldType(StrEnum):
    STRING = "string"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    ENUM = "enum"
    JSON = "json"
    CHEMISTRY = "chemistry"


class OptionList(Base):
    """
    List of allowed options for enum fields or units.
    """

    code: Mapped[str] = mapped_column(String(64), unique=True)
    title: Mapped[str | None] = mapped_column(String(128), default=None)

    items: Mapped[list["OptionItem"]] = relationship(
        back_populates="list",
        cascade="all, delete-orphan",
    )


class OptionItem(Base):
    """
    Single option inside an OptionList.
    """

    list_id: Mapped[int] = mapped_column(
        ForeignKey("option_lists.id", ondelete="CASCADE")
    )
    value: Mapped[str] = mapped_column(String(128))
    label: Mapped[str] = mapped_column(String(256))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    list: Mapped["OptionList"] = relationship(back_populates="items")

    __table_args__ = (
        UniqueConstraint("list_id", "value", name="uq_optionitem_list_value"),
    )


class Form(Base):
    """
    Logical questionnaire (business meaning) with multiple versions.
    """

    name: Mapped[str] = mapped_column(String(128), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Who created this form (admin). Nullable in case user was deleted.
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # When this form was created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    versions: Mapped[list["FormVersion"]] = relationship(
        back_populates="form",
        cascade="all, delete-orphan",
    )

    # Back-reference to creator (User.created_forms)
    creator: Mapped["User | None"] = relationship(
        "User",
        back_populates="created_forms",
    )


class FormVersion(Base):
    """
    Concrete version of a form.
    """

    form_id: Mapped[int] = mapped_column(
        ForeignKey("forms.id", ondelete="CASCADE")
    )
    version_num: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str | None] = mapped_column(Text, default=None)

    form: Mapped["Form"] = relationship(back_populates="versions")
    fields: Mapped[list["FieldVersion"]] = relationship(
        back_populates="form_version",
        cascade="all, delete-orphan",
        order_by="FieldVersion.order",
    )

    __table_args__ = (
        UniqueConstraint(
            "form_id",
            "version_num",
            name="uq_formversion_form_version",
        ),
    )


class Field(Base):
    """
    Logical field (like 'heat_number', 'certificate_type' etc.)
    """

    code: Mapped[str] = mapped_column(String(64), unique=True)
    title: Mapped[str | None] = mapped_column(String(128), default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)

    versions: Mapped[list["FieldVersion"]] = relationship(
        back_populates="field",
        cascade="all, delete-orphan",
    )


class FieldVersion(Base):
    """
    Field inside a particular FormVersion (with label, order, type, units).
    """

    form_version_id: Mapped[int] = mapped_column(
        ForeignKey("form_versions.id", ondelete="CASCADE")
    )
    field_id: Mapped[int] = mapped_column(
        ForeignKey("fields.id", ondelete="CASCADE")
    )

    label: Mapped[str] = mapped_column(String(256))
    type: Mapped[FieldType] = mapped_column(
        SAEnum(FieldType, name="field_type")
    )
    required: Mapped[bool] = mapped_column(Boolean, default=False)
    order: Mapped[int] = mapped_column(Integer, default=0)

    option_list_id: Mapped[int | None] = mapped_column(
        ForeignKey("option_lists.id", ondelete="SET NULL"),
        default=None,
    )
    unit_hint: Mapped[str | None] = mapped_column(String(64), default=None)
    unit_option_list_id: Mapped[int | None] = mapped_column(
        ForeignKey("option_lists.id", ondelete="SET NULL"),
        default=None,
    )

    form_version: Mapped["FormVersion"] = relationship(
        back_populates="fields"
    )
    field: Mapped["Field"] = relationship(back_populates="versions")
    option_list: Mapped["OptionList | None"] = relationship(
        foreign_keys=[option_list_id]
    )
    unit_option_list: Mapped["OptionList | None"] = relationship(
        foreign_keys=[unit_option_list_id]
    )

    # For chemistry-type fields: related chemistry rules/elements
    chemistry_elements = relationship(
        "ChemistryElement",
        back_populates="field_version",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
