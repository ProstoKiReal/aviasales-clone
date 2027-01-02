import httpx
import pytest

from user_service.application.errors import GeocodingError
from user_service.config.geocoding import GeocodingConfig
from user_service.infrastructure.geocoding import PhotonGeocoder


def _config() -> GeocodingConfig:
    return GeocodingConfig(
        BASE_URL="https://photon.test/",
        TIMEOUT_SECONDS=3.0,
        USER_AGENT="test-agent",
    )


def _feature(
    *,
    name: str | None = "Москва",
    state: str | None = None,
    country: str | None = "Россия",
    coordinates: object = None,
) -> dict[str, object]:
    properties: dict[str, object] = {"country": country}
    if name is not None:
        properties["name"] = name
    if state is not None:
        properties["state"] = state
    if coordinates is None:
        coordinates = [37.6173, 55.7558]
    return {
        "type": "Feature",
        "properties": properties,
        "geometry": {"type": "Point", "coordinates": coordinates},
    }


def _geocoder(handler) -> PhotonGeocoder:
    return PhotonGeocoder(_config(), transport=httpx.MockTransport(handler))


async def test_photon_search_sends_params_and_parses_results():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "type": "FeatureCollection",
                "features": [
                    _feature(name="Москва", state="Москва", country="Россия"),
                    _feature(name="Москва", state="Москва", country="Россия"),
                    _feature(name="Казань", state="Татарстан", country="Россия"),
                ],
            },
        )

    geocoder = _geocoder(handler)

    results = await geocoder.search("Моск", 5)

    assert len(requests) == 1
    request = requests[0]
    assert request.url.path == "/api/"
    assert request.url.params["q"] == "Моск"
    assert request.url.params["limit"] == "5"
    assert request.url.params["osm_tag"] == "place"
    assert request.headers["user-agent"] == "test-agent"

    assert [result.label for result in results] == [
        "Москва, Россия",
        "Казань, Татарстан, Россия",
    ]
    assert results[0].name == "Москва"
    assert results[0].region == "Москва"
    assert results[0].country == "Россия"
    assert results[0].latitude == 55.7558
    assert results[0].longitude == 37.6173


async def test_photon_search_respects_limit():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "features": [
                    _feature(name="Москва"),
                    _feature(name="Казань", state="Татарстан"),
                    _feature(name="Сочи", state="Краснодарский край"),
                ],
            },
        )

    results = await _geocoder(handler).search("Моск", 2)

    assert len(results) == 2


async def test_photon_search_skips_invalid_features():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "features": [
                    "not a feature",
                    _feature(name=None),
                    _feature(coordinates=[37.6]),
                    _feature(coordinates=["bad", "bad"]),
                    _feature(coordinates=[True, 55.0]),
                    _feature(name="Москва"),
                ],
            },
        )

    results = await _geocoder(handler).search("Москва")

    assert [result.label for result in results] == ["Москва, Россия"]


async def test_photon_search_wraps_http_errors():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="down")

    with pytest.raises(GeocodingError):
        await _geocoder(handler).search("Москва")


async def test_photon_search_wraps_invalid_json():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json")

    with pytest.raises(GeocodingError):
        await _geocoder(handler).search("Москва")


@pytest.mark.parametrize("payload", [None, [], {}, {"features": "bad"}])
async def test_photon_search_rejects_unexpected_payload(payload):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with pytest.raises(GeocodingError):
        await _geocoder(handler).search("Москва")


def test_geocoding_config_defaults():
    config = GeocodingConfig()

    assert config.BASE_URL == "https://photon.komoot.io"
    assert config.TIMEOUT_SECONDS == 5.0
