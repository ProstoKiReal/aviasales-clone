from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, status


router = APIRouter(
    prefix="/dev",
    tags=["Dev Tools"],
    route_class=DishkaRoute,
)


@router.get("/ping", status_code=status.HTTP_200_OK)
async def pong():
    return {"message": "pong"}
