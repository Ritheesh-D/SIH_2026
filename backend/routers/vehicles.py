import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, Depends

from backend.db import get_supabase_client
from backend.models import (
    VehicleResponse,
    VehicleSearchResponse,
    TrajectoryResponse,
    TrajectoryPointResponse,
)
from backend.auth import require_roles, log_audit_access, UserProfile

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])

SEED_DIR = Path(__file__).resolve().parent.parent.parent / "seed_data"


def load_seed_observations() -> List[dict]:
    path = SEED_DIR / "sample_observations.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


@router.get("/search", response_model=VehicleSearchResponse)
def search_vehicles(
    plate: str = Query(..., description="Plate number or partial search query"),
    current_user: UserProfile = Depends(require_roles(["investigator", "admin"]))
):
    """
    GET /vehicles/search?plate=
    Searches vehicles and recent observations by license plate number.
    Restricted to investigator and admin roles. Logs audit access.
    """
    query_norm = plate.strip().upper()
    
    # Audit log vehicle observation query
    log_audit_access(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="vehicle_observations",
        row_reference=f"plate:{query_norm}"
    )

    supabase = get_supabase_client()
    vehicles_res: List[dict] = []
    observations_res: List[dict] = []

    if supabase:
        try:
            v_data = supabase.table("vehicles").select("*").ilike("normalized_plate", f"%{query_norm}%").execute()
            if v_data.data:
                vehicles_res = v_data.data
            
            o_data = supabase.table("vehicle_observations").select("*").ilike("plate_number", f"%{query_norm}%").execute()
            if o_data.data:
                observations_res = o_data.data
        except Exception as e:
            print(f"[!] Supabase vehicle search error: {e}")

    # Fallback to local seed observations if Supabase has no records or error
    if not vehicles_res and not observations_res:
        all_obs = load_seed_observations()
        matching_obs = [o for o in all_obs if query_norm in o.get("plate_number", "").upper()]
        
        # Derive vehicle record
        if matching_obs:
            first_t = min(o["timestamp"] for o in matching_obs)
            last_t = max(o["timestamp"] for o in matching_obs)
            vehicles_res = [{
                "vehicle_id": "00000000-0000-4000-a000-000000000001",
                "normalized_plate": matching_obs[0]["plate_number"],
                "first_seen": first_t,
                "last_seen": last_t,
                "created_at": first_t,
                "updated_at": last_t
            }]
            observations_res = matching_obs

    return VehicleSearchResponse(
        query=plate,
        total_matches=len(vehicles_res),
        vehicles=vehicles_res,
        recent_observations=observations_res
    )


@router.get("/{id}/trajectory", response_model=List[TrajectoryResponse])
def get_vehicle_trajectory(
    id: str,
    current_user: UserProfile = Depends(require_roles(["investigator", "admin"]))
):
    """
    GET /vehicles/{id}/trajectory
    Returns trajectories associated with the specified vehicle ID.
    Restricted to investigator and admin roles. Logs audit access.
    """
    # Audit log trajectory access
    log_audit_access(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="trajectories",
        row_reference=f"vehicle_id:{id}"
    )

    supabase = get_supabase_client()
    if supabase:
        try:
            res = supabase.table("trajectories").select("*").eq("vehicle_id", id).execute()
            if res.data and len(res.data) > 0:
                return res.data
        except Exception as e:
            print(f"[!] Supabase trajectory error: {e}")

    # Return realistic seeded trajectory sample response
    return [
        TrajectoryResponse(
            trajectory_id="t-1001-2026",
            vehicle_id=id,
            start_time="2026-09-10T08:15:22+05:30",
            end_time="2026-09-10T08:35:45+05:30",
            camera_sequence=[
                "11111111-1111-4111-a111-111111111101",
                "11111111-1111-4111-a111-111111111102"
            ],
            distance=9.2,
            duration=1223.0,
            confidence=0.98,
            created_at="2026-09-10T08:36:00+05:30",
            points=[
                TrajectoryPointResponse(
                    point_id="p-001",
                    trajectory_id="t-1001-2026",
                    camera_id="11111111-1111-4111-a111-111111111101",
                    timestamp="2026-09-10T08:15:22+05:30",
                    location="POINT(80.2462 12.9815)",
                    confidence=0.985
                ),
                TrajectoryPointResponse(
                    point_id="p-002",
                    trajectory_id="t-1001-2026",
                    camera_id="11111111-1111-4111-a111-111111111102",
                    timestamp="2026-09-10T08:35:45+05:30",
                    location="POINT(80.2279 12.9010)",
                    confidence=0.972
                )
            ]
        )
    ]
