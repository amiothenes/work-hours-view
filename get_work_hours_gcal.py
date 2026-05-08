import datetime
import json
import os
import os.path
from dotenv import load_dotenv

load_dotenv()

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

FACTOR = 1  # Multiplier for pay estimates; adjust for deductions if needed

with open("config.json") as f:
    CONFIG = json.load(f)


def ask_for_week():
    week = input("Enter the week number you want to get the work hours for (add -b at the end for biweek, or write a range with ##-##): ")
    year = datetime.datetime.now().year
    if "-" in week:
        start_week, end_week = week.split("-")
        start_of_week = datetime.datetime.strptime(f'{year}-W{int(start_week)}-1', "%Y-W%W-%w")
        end_of_week = datetime.datetime.strptime(f'{year}-W{int(end_week)}-1', "%Y-W%W-%w") + datetime.timedelta(days=6, hours=23, minutes=59, seconds=59)
    else:
        start_of_week = datetime.datetime.strptime(f'{year}-W{int(week.replace("b", ""))-1}-1', "%Y-W%W-%w")
        if "b" in week:
            end_of_week = start_of_week + datetime.timedelta(days=13, hours=23, minutes=59, seconds=59)
        else:
            end_of_week = start_of_week + datetime.timedelta(days=6, hours=23, minutes=59, seconds=59)
    return start_of_week.isoformat() + "Z", end_of_week.isoformat() + "Z"


def get_duration(start, end):
    start = datetime.datetime.fromisoformat(start)
    end = datetime.datetime.fromisoformat(end)
    return end - start


def get_pay_estimate(total_hours, summary):
    matched = next(
        (e for e in CONFIG["classifications"] if e["keyword"] in summary.lower()),
        next(e for e in CONFIG["classifications"] if e["keyword"] == CONFIG["default_keyword"])
    )
    return [total_hours * matched["rate"] * FACTOR, matched["keyword"]]


def get_budgeting_advice(earnings):
    needs = earnings * 0.5
    wants = earnings * 0.3
    savings = earnings * 0.2
    print(f"Budget allocation: \n\tMust Haves: ${needs:.2f} (50%)\n\tWants: ${wants:.2f} (30%)\n\tSavings: ${savings:.2f} (20%)")


def main():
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

        timeMin, timeMax = ask_for_week()
        events_result = (
            service.events()
            .list(
                calendarId=os.environ["GCAL_WORK_CALENDAR_ID"],
                timeMin=timeMin,
                timeMax=timeMax,
                maxResults=99,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])

        if not events:
            print("No upcoming events found.")
            return

        total_hours = 0
        total_pay = 0
        classifications = []
        total_pays = []
        total_hours_each = []

        for event in events:
            start = event["start"].get("dateTime")
            end = event["end"].get("dateTime")
            summary = event.get("summary", "")

            # exclude full day events
            if start and end:
                duration = get_duration(start, end).total_seconds() / 3600
                if duration > 5:  # mandatory break deduction
                    deduction = (duration // 5) * 0.5
                    duration -= deduction
                total_hours += duration
                pay, classification = get_pay_estimate(duration, summary)
                if classification not in classifications:
                    classifications.append(classification)
                    total_pays.append(0)
                    total_hours_each.append(0)
                total_pays[classifications.index(classification)] += pay
                total_hours_each[classifications.index(classification)] += duration
                total_pay += pay
                start_date = start.split("T")[0]
                start_time = start.split("T")[1][:5]
                print(f"{start_date} {start_time}: {summary} ({duration:.2f} hours, ${pay:.2f})")

        print()
        for classification, pay, hours in zip(classifications, total_pays, total_hours_each):
            print(f"Total for {classification}: {hours:.2f} hours, ${pay:.2f}")
        print()
        print(f"Total hours worked that period: {total_hours:.2f}")
        print(f"Total pay estimate that period: ${total_pay:.2f}")
        get_budgeting_advice(total_pay)

    except HttpError as error:
        print(f"An error occurred: {error}")


if __name__ == "__main__":
    main()
