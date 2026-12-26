import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.db import get_supabase_client
from backend.models import HealthCheckResponse
from backend.routers import cameras, vehicles, alerts, analytics, watchlist, admin
from backend.streaming.consumers import trajectory_consumer, alert_consumer, analytics_consumer

# Load environment configuration
load_dotenv()

app = FastAPI(
    title="ANPR Traffic Surveillance System API",
    description="High-performance backend API for automated number plate recognition, vehicle tracking, alerts, and analytics.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for frontend development origins
allowed_origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(cameras.router)
app.include_router(vehicles.router)
app.include_router(alerts.router)
app.include_router(analytics.router)
app.include_router(watchlist.router)
app.include_router(admin.router)


from backend.services.camera_health import start_camera_health_monitor


@app.on_event("startup")
def startup_event():
    """
    Initializes streaming consumers and camera health background task on FastAPI server startup.
    """
    trajectory_consumer.start_consumer()
    alert_consumer.start_consumer()
    analytics_consumer.start_consumer()
    start_camera_health_monitor()




@app.get("/health", response_model=HealthCheckResponse, tags=["Health"])
def health_check():
    """
    GET /health
    Root health check verifying backend status and Supabase connectivity.
    """
    supabase = get_supabase_client()
    db_status = "connected" if supabase is not None else "disconnected (offline/fallback mode)"
    
    return HealthCheckResponse(
        status="healthy",
        database=db_status,
        version="1.0.0"
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
