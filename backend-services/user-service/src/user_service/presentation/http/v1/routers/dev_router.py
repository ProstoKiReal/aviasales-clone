from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

router = APIRouter(
    prefix="/dev",
    tags=["Dev Tools"],
    route_class=DishkaRoute,
)


@router.get("/ping", status_code=status.HTTP_200_OK)
async def pong() -> dict[str, str]:
    return {"message": "pong"}
