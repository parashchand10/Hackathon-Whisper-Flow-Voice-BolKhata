from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.models import init_db
from app.controllers import router

VIEWS_DIR = Path(__file__).resolve().parent / "views"
init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="BolKhata Voice Shop Assistant", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=VIEWS_DIR), name="static")
app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "ok", "app": "BolKhata"}


@app.get("/")
def serve_home():
    return FileResponse(VIEWS_DIR / "index.html")
