import asyncio
import json
import logging
import random
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

from backend.streaming.bus import publish_observation

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("streaming.replay")

SEED_DIR = Path(__file__).resolve().parent.parent.parent / "seed_data"
OBSERVATIONS_FILE = SEED_DIR / "sample_observations.json"


def load_sample_observations() -> List[Dict[str, Any]]:
    """
    Loads observation records from seed_data/sample_observations.json.
    """
    if not OBSERVATIONS_FILE.exists():
        logger.error(f"Observations file not found at {OBSERVATIONS_FILE}")
        return []
    
    with open(OBSERVATIONS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        logger.info(f"Loaded {len(data)} sample observations from {OBSERVATIONS_FILE.name}")
        return data


async def run_replay(
    limit: Optional[int] = None,
    delay_min: float = 1.0,
    delay_max: float = 3.0,
    loop_forever: bool = False
) -> int:
    """
    Replays observation rows as live events with realistic spacing via asyncio.
    Publishes each to the 'observations' channel.
    """
    observations = load_sample_observations()
    if not observations:
        logger.warning("No observations to replay.")
        return 0

    if limit and limit > 0:
        observations = observations[:limit]

    count = 0
    logger.info(f"Starting replay engine. Total items: {len(observations)}, Spacing: {delay_min}-{delay_max}s")

    while True:
        for idx, obs in enumerate(observations, 1):
            plate = obs.get("plate_number", "UNKNOWN")
            camera = obs.get("camera_id", "UNKNOWN")
            timestamp = obs.get("timestamp", "UNKNOWN")

            logger.info(f"[Replay Engine] Replaying event {idx}/{len(observations)} | Plate: {plate} | Camera: {camera} | Timestamp: {timestamp}")

            # Publish observation event asynchronously
            await publish_observation(obs)
            count += 1

            # Wait realistic spacing before next observation
            if idx < len(observations) or loop_forever:
                sleep_duration = random.uniform(delay_min, delay_max)
                await asyncio.sleep(sleep_duration)

        if not loop_forever:
            break

    logger.info(f"Replay completed. Replayed {count} observation events.")
    return count


def main():
    """
    CLI Entrypoint for running replay engine: python -m backend.streaming.replay
    """
    logger.info("Initializing ANPR Replay Engine via CLI...")
    try:
        asyncio.run(run_replay(delay_min=1.0, delay_max=3.0))
    except KeyboardInterrupt:
        logger.info("Replay engine stopped by user.")


if __name__ == "__main__":
    main()
