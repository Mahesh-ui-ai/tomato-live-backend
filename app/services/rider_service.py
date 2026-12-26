from datetime import datetime, timezone, timedelta


def is_rider_online(last_location_at):
    if last_location_at is None:
        return False

    now = datetime.now(timezone.utc)

    # Handle database timestamps without timezone information
    if last_location_at.tzinfo is None:
        last_location_at = last_location_at.replace(
            tzinfo=timezone.utc
        )

    time_difference = now - last_location_at

    return time_difference <= timedelta(seconds=60)