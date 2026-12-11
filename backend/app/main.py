from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import Base, engine
from app.migrations import run_safe_migrations
from app.routers import admin, appointments, auth, directory, engagement, notifications, referrals, student, triage

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_safe_migrations(engine)
    yield


app = FastAPI(
    title="MindBridge API",
    description="AI-Powered University Student Wellbeing Triage, Routing & Tracking Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(directory.router)
app.include_router(triage.router)
app.include_router(referrals.router)
app.include_router(appointments.router)
app.include_router(notifications.router)
app.include_router(student.router)
app.include_router(admin.router)
app.include_router(engagement.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.MINDBRIDGE_ENV,
    }
