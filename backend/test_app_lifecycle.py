
import asyncio
from unittest.mock import patch

from app.main import app, lifespan


async def run_test():

    events = []

    async def fake_backup_scheduler():
        events.append("backup_started")
        await asyncio.Event().wait()

    async def fake_start_queue():
        events.append("queue_started")

    async def fake_stop_queue():
        events.append("queue_stopped")

    def fake_backup_check():
        events.append("backup_checked")

    def fake_recovery():
        events.append("recovery_completed")
        return 2

    with (
        patch("app.main.SQLModel.metadata.create_all") as mock_create,
        patch(
            "app.main.ensure_recent_automatic_backup",
            side_effect=fake_backup_check,
        ),
        patch(
            "app.main.recover_interrupted_jobs",
            side_effect=fake_recovery,
        ),
        patch(
            "app.main.start_processing_queue",
            side_effect=fake_start_queue,
        ),
        patch(
            "app.main.stop_processing_queue",
            side_effect=fake_stop_queue,
        ),
        patch(
            "app.main.automatic_backup_scheduler",
            side_effect=fake_backup_scheduler,
        ),
    ):

        async with lifespan(app):
            events.append("application_running")

        assert mock_create.called

    assert events.index("backup_checked") < events.index("recovery_completed")
    assert events.index("recovery_completed") < events.index("queue_started")
    assert events.index("queue_started") < events.index("application_running")

    assert "queue_stopped" in events

    print("\nAPPLICATION LIFECYCLE TEST: PASSED")
    print("Events:", events)
    print("Database creation: mocked")
    print("Queue shutdown: verified")
    print("REAL DATABASE: NOT MODIFIED")


asyncio.run(run_test())
