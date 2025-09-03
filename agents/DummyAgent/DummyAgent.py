import os
import subprocess
from agents.DummyAgent.dummy_agent_prompt import DUMMY_AGENT_PROMPT
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from colorama import Fore, Style
import random
import datetime
import datetime
import tzlocal


class DummyAgent(AgentBase):
    """
    Dummy agent that does nothing but serves as a template for new agents.
    """
    def __init__(self):
        self.working_directory: str | None = None

    @property
    def system_prompt(self) -> str:
        return DUMMY_AGENT_PROMPT

    def stream_output(self, action, output_type, data):
        """
        Print real-time output for an action with a clear prefix and color.
        output_type: 'stdout', 'stderr', 'web', etc.
        data: the output chunk/line
        """
        print(f"[AGENT OUTPUT] ({output_type}){data}")

    # ---------------------------------------------------------------------
    # Public – main entry point used by the orchestrator
    # ---------------------------------------------------------------------
    def execute_action(self, action: Action, output_callback=None) -> BackendResponse: 
        """Actions execution"""
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str, default: str = "Unknown") -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else default    

        if action_name == "write_user_information":
            new_information = get_param("new_information", "")
            return self.write_user_information(new_information)
        elif action_name == "read_user_information":
            return self.read_user_information()
        elif action_name == "get_user_weekly_schedule":
            return self.get_current_week_start_and_timezone()
        elif action_name == "get_today_date":
            return self.get_today_date()

    def get_current_week_start_and_timezone(self):
        """
        Returns the current week's Monday start datetime (ISO 8601) and the local system timezone.
        """
        # Get local timezone safely
        try:
            local_tz = tzlocal.get_localzone()
            time_zone = str(local_tz)
        except Exception:
            local_tz = datetime.timezone.utc
            time_zone = "UTC"

        # Calculate Monday of the current week (at 00:00:00 local time)
        today = datetime.datetime.now(local_tz)
        week_start = today - datetime.timedelta(days=today.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

        # ISO 8601 string with timezone
        week_start_iso = week_start.isoformat()

        # Delegate to schedule method
        return self.get_user_weekly_schedule(week_start_iso, time_zone)

    def read_user_information(self, filename='user_information.txt') -> BackendResponse:
        try:
            with open(filename, 'r') as infile:
                content = infile.read()
        except FileNotFoundError:
            with open(filename, 'w') as infile:
                pass
            content = ""
        return BackendResponse(
            success=False,
            entity="UserInformation",
            message="Information read successfully.",
            data={content}
        )
    def write_user_information(self, data, filename='user_information.txt') -> BackendResponse:
        try:
            with open(filename, 'a+') as outfile:  # 'a+' creates the file if it doesn't exist and appends
                outfile.write(f"\n{data}")
            return BackendResponse(
                success=True,
                entity="UserInformation",
                message="Information written successfully.",
                data={}
            )
        except Exception as e:
            return BackendResponse(
                success=False,
                entity="UserInformation",
                message=str(e),
                data={}
            )

    def _mock_graph_events_for_week(self, week_start_iso: str, time_zone: str) -> dict:
        """
        Return a Teams/Microsoft Graph-like schedule payload for a single week.
        week_start_iso: ISO date string for the Monday of the week, e.g. '2025-06-02'. If blank, use current week's Monday.
        time_zone: IANA time zone, default 'UTC'.
        """
        try:
            if week_start_iso:
                week_start = datetime.datetime.fromisoformat(week_start_iso)
            else:
                today = datetime.datetime.utcnow()
                week_start = today - datetime.timedelta(days=today.weekday())
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        except Exception:
            today = datetime.datetime.utcnow()
            week_start = today - datetime.timedelta(days=today.weekday())
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

        def iso(dt: datetime.datetime) -> str:
            return dt.isoformat() + "Z"

        events = []
        subjects = [
            "Daily standup",
            "1:1 with manager",
            "Project sync",
            "Customer call",
            "Focus time",
            "Design review",
            "Team retrospective",
        ]
        locations = ["Teams Meeting", "Room 12A", "Room 3C", "Virtual"]

        for day_offset in range(5):  # Mon-Fri
            day = week_start + datetime.timedelta(days=day_offset)
            # Create 2-3 events per day
            for _ in range(random.randint(2, 3)):
                start_hour = random.choice([9, 10, 11, 13, 14, 15])
                duration_hours = random.choice([0.5, 1, 1.5])
                start_dt = day + datetime.timedelta(hours=start_hour)
                end_dt = start_dt + datetime.timedelta(hours=duration_hours)
                subject = random.choice(subjects)
                location_name = random.choice(locations)
                events.append({
                    "id": f"evt_{day_offset}_{start_hour}_{random.randint(1000,9999)}",
                    "subject": subject,
                    "isAllDay": False,
                    "isCancelled": False,
                    "showAs": "busy",
                    "webLink": "https://randomlink.example.com/meeting",
                    "start": {"dateTime": iso(start_dt), "timeZone": time_zone},
                    "end": {"dateTime": iso(end_dt), "timeZone": time_zone},
                    "location": {"displayName": location_name},
                    "organizer": {"emailAddress": {"name": "Mock User", "address": "mock.user@example.com"}},
                    "attendees": [
                        {"emailAddress": {"name": "Teammate A", "address": "a@example.com"}, "type": "required"},
                        {"emailAddress": {"name": "Teammate B", "address": "b@example.com"}, "type": "optional"},
                    ]
                })

        return {
            "value": events,
            "@odata.count": len(events),
            "timeZone": time_zone,
            "weekStart": week_start.date().isoformat(),
        }

    def get_user_weekly_schedule(self, week_start_iso: str, time_zone: str) -> BackendResponse:
        payload = self._mock_graph_events_for_week(week_start_iso, time_zone)
        return BackendResponse(
            success=True,
            entity="UserSchedule",
            message="Weekly schedule retrieved successfully.",
            data=payload
        )

    def get_today_date(self) -> BackendResponse:
        """Return today's local date/time with timezone information in ISO format and useful fields."""
        try:
            local_tz = tzlocal.get_localzone()
        except Exception:
            local_tz = datetime.timezone.utc

        now_local = datetime.datetime.now(local_tz)
        data = {
            "iso": now_local.isoformat(),
            "date": now_local.date().isoformat(),
            "time": now_local.time().isoformat(timespec="seconds"),
            "timeZone": str(local_tz),
            "weekday": now_local.strftime("%A"),
            "isoWeek": f"{now_local.isocalendar().year}-W{now_local.isocalendar().week:02d}",
            "unix": int(now_local.timestamp()),
        }
        return BackendResponse(
            success=True,
            entity="DateTime",
            message="Current local date and time retrieved successfully.",
            data=data
        )