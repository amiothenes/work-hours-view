import datetime
import os
import os.path
from dotenv import load_dotenv

load_dotenv()

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from todoist_api_python.api import TodoistAPI
import pytz

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

MAX_EVENTS_READ = 99


def main():
    api = TodoistAPI(os.environ["TODOIST_API_TOKEN"])

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    timeMin = now_utc.isoformat().replace("+00:00", "Z")
    timeMax = (now_utc + datetime.timedelta(days=7)).isoformat().replace("+00:00", "Z")

    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    try:
        service = build("calendar", "v3", credentials=creds)

        events_result = (
            service.events()
            .list(
                calendarId=os.environ["GCAL_SYNC_CALENDAR_ID"],
                timeMin=timeMin,
                timeMax=timeMax,
                maxResults=MAX_EVENTS_READ,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])

        if not events:
            print("No upcoming events found.")
            return

        for event in events:
            try:
                start_time = datetime.datetime.fromisoformat(event["start"]["dateTime"].replace("Z", "+00:00"))
                end_time = datetime.datetime.fromisoformat(event["end"]["dateTime"].replace("Z", "+00:00"))
                duration = (end_time - start_time).total_seconds() / 60  # minutes

                task = api.add_task(
                    content=event["summary"],
                    due_datetime=start_time.astimezone(pytz.timezone("America/New_York")).isoformat(),
                    duration=duration,
                    duration_unit="minute",
                    due_lang="en",
                    priority=1,
                )
                print(f"Task added: {task.content}")
            except Exception as error:
                print(f"Failed to add task for '{event.get('summary', 'unknown')}': {error}")

    except HttpError as error:
        print(f"An error occurred: {error}")


if __name__ == "__main__":
    main()
