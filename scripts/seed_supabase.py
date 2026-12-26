#!/usr/bin/env python3
"""
Supabase Seeding Script for ANPR Traffic Surveillance System

This script loads sample seed datasets (cameras, observations, watchlist) into a Supabase
(PostgreSQL + PostGIS) database using `supabase-py` and a service role key.
It also derives the `vehicles` table records from vehicle observations by extracting
first_seen and last_seen timestamps for each unique normalized plate.
"""

import os
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

from dotenv import load_dotenv

try:
    from supabase import create_client, Client
except ImportError:
    print("WARNING: 'supabase' package is not installed. Run 'pip install supabase python-dotenv'")
    Client = Any

# Load environment variables from .env file
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SEED_DIR = BASE_DIR / "seed_data"


def load_json_file(file_path: Path) -> List[Dict[str, Any]]:
    """Loads and parses a JSON seed file."""
    if not file_path.exists():
        print(f"[-] Error: Seed file not found: {file_path}")
        sys.exit(1)
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def derive_vehicles_from_observations(observations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Derives unique vehicle records for the `vehicles` table from observation logs.
    Groups observations by normalized plate number and calculates min/max timestamps.
    """
    vehicle_map: Dict[str, Dict[str, Any]] = {}

    for obs in observations:
        plate = obs.get("plate_number", "").strip().upper()
        if not plate:
            continue
        
        obs_time = obs.get("timestamp")
        
        if plate not in vehicle_map:
            vehicle_map[plate] = {
                "normalized_plate": plate,
                "first_seen": obs_time,
                "last_seen": obs_time
            }
        else:
            # Update first_seen if earlier, last_seen if later
            cur_first = vehicle_map[plate]["first_seen"]
            cur_last = vehicle_map[plate]["last_seen"]
            
            if obs_time and (cur_first is None or obs_time < cur_first):
                vehicle_map[plate]["first_seen"] = obs_time
            if obs_time and (cur_last is None or obs_time > cur_last):
                vehicle_map[plate]["last_seen"] = obs_time

    return list(vehicle_map.values())


def seed_supabase_database():
    """Main execution function to seed Supabase database tables."""
    supabase_url = os.getenv("SUPABASE_URL")
    # Supports SUPABASE_SERVICE_ROLE_KEY or SUPABASE_SERVICE_KEY or SUPABASE_KEY
    supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        print("[!] Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY in environment or .env file.")
        print("Please check your .env configuration.")
        sys.exit(1)

    print(f"[+] Connecting to Supabase instance at {supabase_url}...")
    supabase: Client = create_client(supabase_url, supabase_key)

    # 1. Load cameras seed data
    cameras_file = SEED_DIR / "sample_cameras.json"
    cameras_data = load_json_file(cameras_file)
    print(f"[+] Seeding {len(cameras_data)} cameras...")
    cam_response = supabase.table("cameras").upsert(cameras_data).execute()
    print(f"    [->] Successfully upserted cameras.")

    # 2. Load watchlist seed data
    watchlist_file = SEED_DIR / "sample_watchlist.json"
    watchlist_data = load_json_file(watchlist_file)
    print(f"[+] Seeding {len(watchlist_data)} watchlist records...")
    wl_response = supabase.table("watchlist").upsert(watchlist_data).execute()
    print(f"    [->] Successfully upserted watchlist.")

    # 3. Load vehicle_observations seed data
    obs_file = SEED_DIR / "sample_observations.json"
    obs_data = load_json_file(obs_file)
    print(f"[+] Seeding {len(obs_data)} vehicle observations...")
    obs_response = supabase.table("vehicle_observations").upsert(obs_data).execute()
    print(f"    [->] Successfully upserted vehicle observations.")

    # 4. Derive and seed vehicles master table
    vehicles_data = derive_vehicles_from_observations(obs_data)
    print(f"[+] Derived {len(vehicles_data)} unique vehicle records from observations. Seeding 'vehicles' table...")
    veh_response = supabase.table("vehicles").upsert(vehicles_data, on_conflict="normalized_plate").execute()
    print(f"    [->] Successfully upserted vehicles table.")

    print("\n[✔] Database seeding complete!")


if __name__ == "__main__":
    seed_supabase_database()
