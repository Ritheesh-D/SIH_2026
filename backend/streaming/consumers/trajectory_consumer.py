import asyncio
import logging
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from backend.streaming.bus import subscribe_to_observations
from backend.utils.time_utils import normalize_timestamp_utc

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("consumers.trajectory")

# GAP THRESHOLD: 10 minutes (600 seconds)
GAP_THRESHOLD_SECONDS = 600.0

# In-memory store of active trajectories per plate: { plate: List[point_dict] }
_active_trajectories: Dict[str, List[Dict[str, Any]]] = {}


def process_observation(observation: Dict[str, Any]) -> None:
    """
    Appends new observation to plate's trajectory build history.
    If the time gap between consecutive observations for a plate exceeds 10 minutes (600s),
    marks the trajectory segment as a 'gap' rather than connecting them continuously.
    """
    plate = observation.get("plate_number", "UNKNOWN")
    camera = observation.get("camera_id", "UNKNOWN")
    raw_timestamp = observation.get("timestamp")
    utc_timestamp = normalize_timestamp_utc(raw_timestamp)
    
    current_dt = datetime.fromisoformat(utc_timestamp)

    if plate not in _active_trajectories:
        _active_trajectories[plate] = []

    history = _active_trajectories[plate]

    has_gap = False
    gap_duration = 0.0
    segment_status = "continuous"

    if history:
        last_point = history[-1]
        last_dt = datetime.fromisoformat(last_point["timestamp"])
        gap_duration = (current_dt - last_dt).total_seconds()

        if gap_duration > GAP_THRESHOLD_SECONDS:
            has_gap = True
            segment_status = "gap"
            logger.warning(
                f"[TrajectoryConsumer] Time gap threshold exceeded for plate {plate}! "
                f"Gap: {gap_duration:.1f}s (> {GAP_THRESHOLD_SECONDS}s). Segment marked as GAP."
            )

    point_entry = {
        "event_id": observation.get("event_id"),
        "observation_id": observation.get("observation_id"),
        "camera_id": camera,
        "timestamp": utc_timestamp,
        "location": observation.get("location"),
        "ocr_confidence": observation.get("ocr_confidence"),
        "has_gap": has_gap,
        "segment_status": segment_status,
        "gap_duration_seconds": gap_duration if has_gap else 0.0
    }

    history.append(point_entry)
    point_count = len(history)

    logger.info(
        f"[TrajectoryConsumer] Processed plate: {plate}, camera: {camera}, timestamp: {utc_timestamp} | "
        f"Points: {point_count} | Status: {segment_status}"
    )


def start_consumer() -> None:
    """
    Registers consumer callback with observation bus.
    """
    subscribe_to_observations(process_observation)
    logger.info("[TrajectoryConsumer] Subscribed to observation stream with gap detection enabled.")


def get_trajectories() -> Dict[str, List[Dict[str, Any]]]:
    return _active_trajectories


def clear_trajectories_store() -> None:
    global _active_trajectories
    _active_trajectories = {}


def main():
    logger.info("Starting Trajectory Consumer standalone listener...")
    start_consumer()
    try:
        loop = asyncio.get_event_loop()
        loop.run_forever()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Trajectory Consumer stopped.")


if __name__ == "__main__":
    main()
