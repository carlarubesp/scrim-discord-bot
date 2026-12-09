import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    token: str
    channel_origin_id: int
    channel_destination_id: int
    guild_id: int | None
    archive_after_days: int
    reminder_minutes: int
    timezone: ZoneInfo
    database_path: str


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing {name} in the .env file (see .env.example)")
    return value


def load_config() -> Config:
    load_dotenv()
    guild_id = os.getenv("GUILD_ID")
    return Config(
        token=_required("DISCORD_TOKEN"),
        channel_origin_id=int(_required("CHANNEL_ORIGIN_ID")),
        channel_destination_id=int(_required("CHANNEL_DESTINATION_ID")),
        guild_id=int(guild_id) if guild_id else None,
        archive_after_days=int(os.getenv("ARCHIVE_AFTER_DAYS", "3")),
        reminder_minutes=int(os.getenv("REMINDER_MINUTES", "30")),
        timezone=ZoneInfo(os.getenv("TIMEZONE", "Europe/Madrid")),
        database_path=os.getenv("DATABASE_PATH", "data/scrims.db"),
    )
