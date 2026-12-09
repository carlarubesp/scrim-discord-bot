# Scrim Discord Bot

[![CI](https://github.com/carlarubesp/scrim-discord-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/carlarubesp/scrim-discord-bot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![discord.py](https://img.shields.io/badge/discord.py-2.x-5865F2)

A small Discord bot I built for the esports team I played with to stop scrims from getting lost in the chat. It schedules scrims, pings the people who said they're playing, keeps a win/loss record against every team, and keeps the scrims channel clean by archiving old posts.

## Features

| Command | What it does |
| --- | --- |
| `/scrim opponent date time [notes]` | Posts the scrim with ✅ / ❌ reactions so players can confirm |
| `/upcoming` | Lists the next scheduled scrims |
| `/result opponent score` | Saves a result, like `2-1`, and shows the record against that team |
| `/history [opponent]` | Overall record per team, or the last games against one team |
| `/archive` | Archives old posts right away (needs *Manage Messages*) |

Running in the background:

- **Reminders:** 30 minutes before a scrim, the bot mentions everyone who reacted ✅.
- **Auto-archive:** once a day, posts in the scrims channel older than 3 days are moved to the archive channel, keeping the original author, date, attachments and embeds.

Dates accept `2026-12-24` or `24/12`, and times are read in the team's timezone (`Europe/Madrid` by default), then shown to each player in their own local time.

## Setup

1. Create an application and bot in the [Discord developer portal](https://discord.com/developers/applications), turn on the **Message Content** intent and invite it with the `bot` and `applications.commands` scopes.
2. Copy `.env.example` to `.env` and fill in the token and channel IDs. Setting `GUILD_ID` makes slash commands appear instantly.
3. Install and run:

```bash
pip install -r requirements.txt
python src/main.py
```

Or with Docker:

```bash
docker build -t scrim-bot .
docker run --env-file .env -v scrim-data:/app/data scrim-bot
```

## Configuration

| Variable | Default | |
| --- | --- | --- |
| `DISCORD_TOKEN` | | Bot token |
| `CHANNEL_ORIGIN_ID` | | Channel where scrims are posted |
| `CHANNEL_DESTINATION_ID` | | Archive channel |
| `GUILD_ID` | | Optional, syncs commands to one server instantly |
| `ARCHIVE_AFTER_DAYS` | `3` | Age at which posts are archived |
| `REMINDER_MINUTES` | `30` | How long before a scrim the reminder is sent |
| `TIMEZONE` | `Europe/Madrid` | Timezone used to read `/scrim` dates |
| `DATABASE_PATH` | `data/scrims.db` | SQLite file for scrims and results |

## Project structure

```
src/
├── main.py          # Bot setup and slash command sync
├── config.py        # Reads .env
├── db.py            # SQLite storage for scrims and results
├── utils.py         # Date and score parsing
└── cogs/
    ├── archive.py   # Auto-archive and /archive
    └── scrims.py    # /scrim, reminders, /result, /history
tests/               # pytest suite, run in CI with ruff
```

## Development

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest
```
