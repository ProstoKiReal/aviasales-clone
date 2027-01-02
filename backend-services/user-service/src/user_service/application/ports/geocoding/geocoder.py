from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GeocodingResult:
    label: str
    name: str
    region: str | None
    country: str | None
    latitude: float
    longitude: float


class Geocoder(Protocol):
    async def search(
        self,
        query: str,
        limit: int = 5,
    ) -> list[GeocodingResult]: ...
