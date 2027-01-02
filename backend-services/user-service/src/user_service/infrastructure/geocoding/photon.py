import httpx
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from user_service.application.errors import GeocodingError
from user_service.application.ports.geocoding import Geocoder, GeocodingResult
from user_service.config.geocoding import GeocodingConfig

PLACE_OSM_TAG = "place"


class _PhotonResponse(BaseModel):
    features: list[object]


class _PhotonProperties(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    city: str | None = None
    state: str | None = None
    county: str | None = None
    country: str | None = None

    @field_validator("*", mode="before")
    @classmethod
    def clean_string(cls, value: object) -> str | None:
        if not isinstance(value, str):
            return None
        stripped = value.strip()
        return stripped or None

    @property
    def place_name(self) -> str | None:
        return self.name or self.city

    @property
    def region(self) -> str | None:
        return self.state or self.county


class _PhotonGeometry(BaseModel):
    coordinates: tuple[float, float]

    @field_validator("coordinates", mode="before")
    @classmethod
    def parse_coordinates(cls, value: object) -> tuple[float, float]:
        if not isinstance(value, (list, tuple)) or len(value) < 2:
            raise ValueError
        longitude, latitude = value[0], value[1]
        if isinstance(longitude, bool) or isinstance(latitude, bool):
            raise ValueError  # noqa: TRY004 - pydantic expects ValueError in validators
        return float(longitude), float(latitude)


class _PhotonFeature(BaseModel):
    properties: _PhotonProperties
    geometry: _PhotonGeometry


class PhotonGeocoder(Geocoder):
    def __init__(
        self,
        config: GeocodingConfig,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = config.BASE_URL.rstrip("/")
        self.timeout = config.TIMEOUT_SECONDS
        self.user_agent = config.USER_AGENT
        self.transport = transport

    async def search(
        self,
        query: str,
        limit: int = 5,
    ) -> list[GeocodingResult]:
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent},
                transport=self.transport,
            ) as client:
                response = await client.get(
                    "/api/",
                    params={
                        "q": query,
                        "limit": limit,
                        "osm_tag": PLACE_OSM_TAG,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as err:
            raise GeocodingError() from err

        try:
            data = _PhotonResponse.model_validate(payload)
        except ValidationError as err:
            raise GeocodingError() from err

        results: list[GeocodingResult] = []
        seen_labels: set[str] = set()
        for feature in data.features:
            result = self._parse_feature(feature)
            if result is None or result.label in seen_labels:
                continue
            seen_labels.add(result.label)
            results.append(result)
            if len(results) >= limit:
                break
        return results

    @staticmethod
    def _parse_feature(feature: object) -> GeocodingResult | None:
        try:
            parsed = _PhotonFeature.model_validate(feature)
        except ValidationError:
            return None

        name = parsed.properties.place_name
        if name is None:
            return None

        region = parsed.properties.region
        country = parsed.properties.country
        longitude, latitude = parsed.geometry.coordinates
        return GeocodingResult(
            label=_build_label(name, region, country),
            name=name,
            region=region,
            country=country,
            latitude=latitude,
            longitude=longitude,
        )


def _build_label(
    name: str,
    region: str | None,
    country: str | None,
) -> str:
    parts: list[str] = []
    seen: set[str] = set()
    for part in (name, region, country):
        if part is None:
            continue
        key = part.casefold()
        if key in seen:
            continue
        seen.add(key)
        parts.append(part)
    return ", ".join(parts)
