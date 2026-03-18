from fastapi import APIRouter
from app.api.v1.endpoints import market, login, scheduler, users, roles, permissions, user_roles, refresh_token

api_router = APIRouter()
api_router.include_router(login.router, tags=["login"])
api_router.include_router(refresh_token.router, tags=["login"])
api_router.include_router(market.router, prefix="/market", tags=["market"])
api_router.include_router(scheduler.router, prefix="/scheduler", tags=["scheduler"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["permissions"])
api_router.include_router(user_roles.router, prefix="/user-roles", tags=["user-roles"])
