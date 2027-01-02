from unittest.mock import AsyncMock

import pytest

from user_service.application.errors import GeocodingError
from user_service.application.ports.geocoding import Geocoder, GeocodingResult
from user_service.application.usecases.profiles.errors import (
    LocationQueryTooShortError,
)
from user_service.application.usecases.profiles.search_locations import (
    SearchLocationsUseCase,
)


def _make_geocoder() -> AsyncMock:
    geocoder = AsyncMock(spec=Geocoder)
    geocoder.search.return_value = [
        GeocodingResult(
            label="Москва, Россия",
            name="Москва",
            region="Москва",
            country="Россия",
            latitude=55.75,
            longitude=37.61,
        ),
    ]
    return geocoder


async def test_search_locations_maps_results():
    geocoder = _make_geocoder()
    usecase = SearchLocationsUseCase(geocoder)

    results = await usecase("  Моск  ", 4)

    assert len(results) == 1
    assert results[0].label == "Москва, Россия"
    assert results[0].name == "Москва"
    assert results[0].region == "Москва"
    assert results[0].country == "Россия"
    assert results[0].latitude == 55.75
    assert results[0].longitude == 37.61
    geocoder.search.assert_awaited_once_with("Моск", 4)


@pytest.mark.parametrize(("requested", "expected"), [(0, 1), (100, 10), (5, 5)])
async def test_search_locations_clamps_limit(requested, expected):
    geocoder = _make_geocoder()
    usecase = SearchLocationsUseCase(geocoder)

    await usecase("Москва", requested)

    geocoder.search.assert_awaited_once_with("Москва", expected)


@pytest.mark.parametrize("query", ["", " ", "a"])
async def test_search_locations_rejects_too_short_query(query):
    geocoder = _make_geocoder()
    usecase = SearchLocationsUseCase(geocoder)

    with pytest.raises(LocationQueryTooShortError):
        await usecase(query)

    geocoder.search.assert_not_awaited()


async def test_search_locations_propagates_geocoding_error():
    geocoder = AsyncMock(spec=Geocoder)
    geocoder.search.side_effect = GeocodingError()
    usecase = SearchLocationsUseCase(geocoder)

    with pytest.raises(GeocodingError):
        await usecase("Москва")
