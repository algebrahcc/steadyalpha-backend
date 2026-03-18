from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from contextlib import asynccontextmanager
from app.core.config import settings
from app.api.v1.api import api_router
from app.db.session import engine
from app.admin import BondBasicAdmin, BondDailyAdmin
from sqladmin import Admin
from app.core.logging import setup_logging
from app.core.exceptions import (
    validation_exception_handler,
    http_exception_handler,
    global_exception_handler,
)
# 导入调度器
from app.scheduler.scheduler import init_scheduler, shutdown_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化调度器
    await init_scheduler()
    yield
    # 关闭时清理调度器
    await shutdown_scheduler()

def get_application() -> FastAPI:
   application = FastAPI(
       title=settings.PROJECT_NAME,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan  # 添加生命周期管理
    )

    # 配置 CORS - 允许前端访问
   application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:9527",  # Soybean Admin 默认端口
            "http://localhost:3000",
            "http://localhost:8080",
            "http://127.0.0.1:9527",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

   application.add_exception_handler(RequestValidationError, validation_exception_handler)
   application.add_exception_handler(HTTPException, http_exception_handler)
   application.add_exception_handler(Exception, global_exception_handler)

   application.include_router(api_router, prefix=settings.API_V1_STR)

   return application

app = get_application()
setup_logging()

admin = Admin(app, engine)
admin.add_view(BondBasicAdmin)
admin.add_view(BondDailyAdmin)

@app.get("/")
def root():
   return {"message": "Welcome to SteadyAlpha API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
