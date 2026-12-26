from dishka.integrations.fastapi import DishkaRoute
from fastapi_error_map import ErrorAwareRoute


class ErrorAwareDishkaRoute(ErrorAwareRoute, DishkaRoute):
    pass
