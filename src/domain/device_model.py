"""Define device models in the campus catalog and their descriptive attributes.

A device model describes a type of device, such as a MacBook Pro M2,
which can have multiple physical units owned by the campus.
"""

from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class DeviceModel:
    id: UUID
    name: str
    model: str
    brand: str
    category: str
    specifications: dict[str, str | int | bool | list[str]] = field(
        default_factory=dict
    )
