from dishka import Provider, Scope, provide

from user_service.application.ports.geocoding import Geocoder
from user_service.config import Config
from user_service.infrastructure.geocoding import PhotonGeocoder


class GeocodingProvider(Provider):
    scope = Scope.APP

    @provide
    def get_geocoder(self, config: Config) -> Geocoder:
        return PhotonGeocoder(config.geocoding)
