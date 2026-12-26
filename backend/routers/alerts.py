import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Query, Depends

from backend.db import get_supabase_client
from backend.models import AlertResponse
from backend.auth import require_roles, UserProfile

router = APIRouter(prefix="/alerts", tags=["Alerts"])

SEED_DIR = Path(__file__).resolve().parent.parent.parent / "seed_data"


def generate_fallback_alerts() -> List[dict]:
    """Fallback generator for real seeded alert rows."""
    return [
        {
            "alert_id": "a-1011-2026",
            "plate_number": "TN 07 CB 4821",
            "camera_id": "11111111-1111-4111-a111-111111111101",
            "alert_type": "Watchlist Match - Stolen Vehicle",
            "timestamp": "2026-09-10T08:15:22+05:30",
            "severity": "Critical",
            "confidence": 0.985,
            "status": "New",
            "created_at": "2026-09-10T08:15:25+05:30",
        },
        {
            "alert_id": "a-1012-2026",
            "plate_number": "TN 38 B 9999",
            "camera_id": "88888888-8888-4888-a888-888888888801",
            "alert_type": "Watchlist Match - Wanted Criminal",
            "timestamp": "2026-09-10T15:30:00+05:30",
            "severity": "Critical",
            "confidence": 0.973,
            "status": "Investigating",
            "created_at": "2026-09-10T15:30:05+05:30",
        },
        {
            "alert_id": "a-1013-2026",
            "plate_number": "TN 59 AB 1008",
            "camera_id": "11111111-1111-4111-a111-111111111106",
            "alert_type": "Commercial Tax Evasion Flag",
            "timestamp": "2026-09-10T10:40:19+05:30",
            "severity": "High",
            "confidence": 0.932,
            "status": "Acknowledged",
            "created_at": "2026-09-10T10:40:22+05:30",
        },
        {
            "alert_id": "a-1014-2026",
            "plate_number": "TN 70 K 3321",
            "camera_id": "22222222-2222-4222-a222-222222222203",
            "alert_type": "Expired Permit / Route Violation",
            "timestamp": "2026-09-10T12:30:00+05:30",
            "severity": "Medium",
            "confidence": 0.954,
            "status": "New",
            "created_at": "2026-09-10T12:30:02+05:30",
        },
        {
            "alert_id": "a-1015-2026",
            "plate_number": "TN 23 AP 6001",
            "camera_id": "44444444-4444-4444-a444-444444444401",
            "alert_type": "Suspected Duplicate/Cloned Plate",
            "timestamp": "2026-09-10T14:05:00+05:30",
            "severity": "Critical",
            "confidence": 0.967,
            "status": "New",
            "created_at": "2026-09-10T14:05:04+05:30",
        },
    ]


@router.get("", response_model=List[AlertResponse])
def get_alerts(
    status: Optional[str] = Query(None, description="Filter by status (New, Acknowledged, Investigating, Resolved)"),
    severity: Optional[str] = Query(None, description="Filter by severity (Critical, High, Medium, Low)"),
    current_user: UserProfile = Depends(require_roles(["investigator", "traffic_operator", "admin"]))
):

    """
    GET /alerts
    Retrieves system security and ANPR traffic surveillance alerts.
    """
    supabase = get_supabase_client()
    if supabase:
        try:
            query = supabase.table("alerts").select("*")
            if status:
                query = query.eq("status", status)
            if severity:
                query = query.eq("severity", severity)
            res = query.execute()
            if res.data and len(res.data) > 0:
                return res.data
        except Exception as e:
            print(f"[!] Supabase alerts fetch error: {e}")

    # Fallback to generated seed alerts
    alerts = generate_fallback_alerts()
    if status:
        alerts = [a for a in alerts if a["status"].lower() == status.lower()]
    if severity:
        alerts = [a for a in alerts if a["severity"].lower() == severity.lower()]

    return alerts
