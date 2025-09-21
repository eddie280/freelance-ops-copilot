"""
Timezone utilities for Australian/Brisbane timezone.
"""

import pytz
from datetime import datetime

# Eddie's timezone - Brisbane/Australia
BRISBANE_TZ = pytz.timezone('Australia/Brisbane')


def now_brisbane() -> datetime:
    """Get current time in Brisbane timezone."""
    return datetime.now(BRISBANE_TZ)


def to_brisbane(dt: datetime) -> datetime:
    """Convert datetime to Brisbane timezone."""
    if dt.tzinfo is None:
        # Assume UTC if no timezone
        dt = pytz.UTC.localize(dt)
    return dt.astimezone(BRISBANE_TZ)


def format_brisbane_time(dt: datetime) -> str:
    """Format datetime in Brisbane timezone for display."""
    brisbane_dt = to_brisbane(dt)
    return brisbane_dt.strftime('%Y-%m-%d %H:%M %Z')