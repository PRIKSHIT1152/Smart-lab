from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine

# Models
from app.models.lab import Lab
from app.models.user import User
from app.models.patient import Patient
from app.models.test import LabTest, TestParameter
from app.models.booking import Booking, BookingItem
from app.models.sample import Sample, SampleItem, SampleStatusHistory
from app.models.report import ReportApprover, Report, ReportResult, ReportHistory
from app.models.payment import Payment, PaymentHistory

# Existing Routers
from app.routers.auth import router as auth_router
from app.routers.patients import router as patients_router
from app.routers.tests import router as tests_router
from app.routers.bookings import router as bookings_router
from app.routers.samples import router as samples_router
from app.routers.reports import router as reports_router
from app.routers.payments import router as payments_router
from app.routers.dashboard import router as dashboard_router

# Super Admin Router
from app.routers.super_admin import router as super_admin_router

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Lab",
    description="Multi-Lab Pathology Management SaaS",
    version="1.1.0"
)

# Register each router exactly once
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(tests_router)
app.include_router(bookings_router)
app.include_router(samples_router)
app.include_router(reports_router)
app.include_router(payments_router)
app.include_router(dashboard_router)
app.include_router(super_admin_router)


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "database": "connected"
    }


@app.get("/api")
def api_home():
    return {
        "application": "Smart Lab",
        "status": "running",
        "model": "Multi-Lab SaaS"
    }


app.mount(
    "/",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)



