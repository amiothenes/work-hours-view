# Work Hours View

Two scripts that pull Google Calendar events to calculate work hours and pay by role, and to push shifts into Todoist as time-blocked tasks.

## Architecture

<img src="https://i.imgur.com/tDQREpR.png" width="300" alt="Architecture diagram">

*Both scripts authenticate against Google Calendar read-only via OAuth 2.0.
`get_work_hours_gcal.py` classifies and aggregates locally using `config.json`
and prints a pay report to stdout. `cal_to_todoist.py` mirrors the same events
as time-blocked tasks in Todoist.*

## How it works

- `get_work_hours_gcal.py` prompts for a week number (single, biweek `18b`, or range `17-18`), fetches all timed events from that window, and classifies each by matching keywords in the event name against `config.json`
- Hours and pay are totaled per classification; shifts longer than 5 hours get a 30-minute break deduction per 5-hour block
- Pay is estimated using the rate defined in `config.json` for the matched role, then split into a 50/30/20 budget breakdown (needs / wants / savings)
- `cal_to_todoist.py` fetches events in the next 7 days and creates a Todoist task for each one with the event name, start time (America/New_York), and exact duration in minutes
- Both scripts use OAuth 2.0 with `credentials.json` and cache the token in `token.json`; a browser flow runs on first use

## Configuration

Edit `config.json` to add, remove, or rename roles and set your pay rates:

```json
{
  "classifications": [
    { "keyword": "eng",    "role": "Engineer",      "rate": 42.50 },
    { "keyword": "tech",   "role": "Technician",    "rate": 31.75 },
    { "keyword": "coord",  "role": "Coordinator",   "rate": 27.00 },
    { "keyword": "analyst","role": "Analyst",       "rate": 38.25 },
    { "keyword": "admin",  "role": "Administrator", "rate": 24.50 }
  ],
  "default_keyword": "admin"
}
```

`keyword` is matched against the Google Calendar event name (case-insensitive). If no keyword matches, the role set as `default_keyword` is used.

## Usage

```
cp .env.example .env   # fill in your token and calendar IDs
pip install -r requirements.txt

python get_work_hours_gcal.py   # prompts for week number, prints hours + pay
python cal_to_todoist.py        # syncs next 7 days of calendar events to Todoist
```

Required environment variables (see `.env.example`):
- `GCAL_WORK_CALENDAR_ID` — calendar ID for `get_work_hours_gcal.py`
- `GCAL_SYNC_CALENDAR_ID` — calendar ID for `cal_to_todoist.py`
- `TODOIST_API_TOKEN` — personal API token from Todoist developer settings

Required files (not committed):
- `credentials.json` — OAuth 2.0 client secret downloaded from Google Cloud Console
- `token.json` — generated automatically on first run

## Tech stack

- Python 3.11+
- google-api-python-client
- google-auth-oauthlib
- todoist-api-python
- pytz
- python-dotenv
