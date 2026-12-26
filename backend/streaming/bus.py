import asyncio
import json
import logging
import uuid
from typing import Callable, List, Dict, Any, Set, Awaitable, Union, Optional

from backend.db import get_supabase_client
from backend.utils.time_utils import normalize_timestamp_utc
from backend.utils.retry import retry_with_backoff, async_retry_with_backoff

logger = logging.getLogger("streaming.bus")

# Type for subscriber callback (can be async or sync)
SubscriberCallback = Callable[[Dict[str, Any]], Union[None, Awaitable[None]]]

_subscribers: List[SubscriberCallback] = []
# Set of processed event IDs for idempotency check-then-skip
_processed_event_ids: Set[str] = set()
# In-memory stored vehicle observations table (for fallback querying & idempotency verification)
_vehicle_observations_db: List[Dict[str, Any]] = []


def subscribe_to_observations(callback: SubscriberCallback) -> None:
    """
    Subscribes an async or sync callback to receive observation events.
    """
    if callback not in _subscribers:
        _subscribers.append(callback)
        logger.info(f"Subscribed new consumer to observations channel. Total subscribers: {len(_subscribers)}")


def unsubscribe_from_observations(callback: SubscriberCallback) -> None:
    """
    Unsubscribes a callback from observation events.
    """
    if callback in _subscribers:
        _subscribers.remove(callback)


def is_event_processed(event_id: str) -> bool:
    """
    Checks if an event_id has already been ingested/processed.
    """
    return event_id in _processed_event_ids


def get_stored_vehicle_observations() -> List[Dict[str, Any]]:
    """
    Returns stored vehicle observations list.
    """
    return list(_vehicle_observations_db)


def clear_processed_events_store() -> None:
    """
    Clears idempotency store and vehicle observations DB for testing.
    """
    global _processed_event_ids, _vehicle_observations_db
    _processed_event_ids.clear()
    _vehicle_observations_db.clear()


async def publish_observation(observation: Dict[str, Any]) -> bool:
    """
    Publishes an observation event to subscribers with idempotency check.
    Returns True if processed, False if skipped as duplicate.
    """
    obs_id = observation.get("observation_id", str(uuid.uuid4()))
    # Ensure unique event_id per observation payload
    event_id = observation.get("event_id") or f"evt-{obs_id}"
    observation["event_id"] = event_id
    observation["observation_id"] = obs_id

    # Normalize timestamp to UTC ISO
    observation["timestamp"] = normalize_timestamp_utc(observation.get("timestamp"))

    # IDEMPOTENCY CHECK-THEN-SKIP:
    if is_event_processed(event_id):
        logger.warning(f"[Idempotency] Duplicate event_id '{event_id}' detected! Skipping re-processing.")
        return False

    # Mark as processed
    _processed_event_ids.add(event_id)
    _vehicle_observations_db.append(dict(observation))

    # Save to Supabase vehicle_observations table if connected (wrapped in retry)
    supabase = get_supabase_client()
    if supabase:
        try:
            @retry_with_backoff(max_retries=2, initial_delay=0.05, buffer_on_failure=True)
            def _insert_obs():
                supabase.table("vehicle_observations").insert({
                    "event_id": event_id,
                    "observation_id": obs_id,
                    "camera_id": observation.get("camera_id"),
                    "plate_number": observation.get("plate_number"),
                    "timestamp": observation.get("timestamp"),
                    "location": observation.get("location"),
                    "ocr_confidence": observation.get("ocr_confidence", 0.95),
                    "vehicle_type": observation.get("vehicle_type", "Car"),
                    "direction": observation.get("direction", "Northbound"),
                    "image_ref": observation.get("image_ref")
                }).execute()
            _insert_obs()
        except Exception as e:
            logger.debug(f"[Bus] Supabase observation insert log (handled/buffered): {e}")

    # 1. Dispatch to local subscribers
    for callback in list(_subscribers):
        try:
            if asyncio.iscoroutinefunction(callback):
                await callback(observation)
            else:
                callback(observation)
        except Exception as e:
            logger.error(f"Error in observation subscriber callback {callback}: {e}")

    # 2. Dispatch to Supabase Realtime broadcast channel if available
    if supabase and hasattr(supabase, "realtime"):
        try:
            realtime_client = getattr(supabase, "realtime", None)
            if realtime_client and hasattr(realtime_client, "channel"):
                chan = realtime_client.channel("observations")
                if hasattr(chan, "send_broadcast"):
                    await chan.send_broadcast(event="observation", payload=observation)
        except Exception as e:
            logger.debug(f"Supabase Realtime broadcast log (handled): {e}")

    return True
