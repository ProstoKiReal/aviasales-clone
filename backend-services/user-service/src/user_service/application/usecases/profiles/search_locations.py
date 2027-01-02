from user_service.application.ports.geocoding import Geocoder
from user_service.application.usecases.profiles.dtos import LocationSuggestionDTO
from user_service.application.usecases.profiles.errors import LocationQueryTooShortError

MIN_LOCATION_QUERY_LENGTH = 2
MAX_LOCATION_LIMIT = 10


class SearchLocationsUseCase:
    def __init__(self, geocoder: Geocoder) -> None:
        self.geocoder = geocoder

    async def __call__(
        self,
        query: str,
        limit: int = 5,
    ) -> list[LocationSuggestionDTO]:
        normalized = query.strip()
        if len(normalized) < MIN_LOCATION_QUERY_LENGTH:
            raise LocationQueryTooShortError()

        safe_limit = max(1, min(limit, MAX_LOCATION_LIMIT))
        results = await self.geocoder.search(normalized, safe_limit)
        return [
            LocationSuggestionDTO(
                label=result.label,
                name=result.name,
                region=result.region,
                country=result.country,
                latitude=result.latitude,
                longitude=result.longitude,
            )
            for result in results
        ]
