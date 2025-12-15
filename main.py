from decouple import config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi_csrf_protect import CsrfProtect
from fastapi_csrf_protect.exceptions import CsrfProtectError

from db.connection import engine
from db.models import Base
from routers.route_auth import router as auth_router
from routers.route_threads import router as threads_router
from schemas import CsrfSettings, SuccessMsg

app = FastAPI()

# 開発用と本番用の設定を切り替える
ENV = config("ENV", default="development")

if ENV == "development":
    Base.metadata.create_all(bind=engine)
    origins = [
        "http://localhost:3000",
    ]
    print("Development environment: Tables created automatically")
else:
    # 本番環境: Alembic でマイグレーション管理
    # main.py ではテーブル作成を行わない
    origins = ["https://your-production-domain.com"]
    print(
        "Production environment: Tables must be created/updated"
        "via Alembic migration"
    )

app.include_router(auth_router)
app.include_router(threads_router)


@CsrfProtect.load_config
def get_csrf_config():
    return CsrfSettings()


@app.exception_handler(CsrfProtectError)
def csrf_protect_exception_handler(request: Request, exc: CsrfProtectError):
    return JSONResponse(
        status_code=exc.status_code, content={"detail": exc.message}
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["X-CSRF-Token", "Content-Type"],
)


@app.get("/", response_model=SuccessMsg)
def root():
    return {"message": "Welcome to Fast Api"}
