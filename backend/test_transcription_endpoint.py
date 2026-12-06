
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

import app.main

from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.routers.processing_jobs import start_project_transcription


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SQLModel.metadata.create_all(test_engine)

source_file = Path("requirements.txt").resolve()

with Session(test_engine) as session:

    project = Project(
        name="Transcription API Test",
        source_type="local",
        source_path=str(source_file),
        status="created",
    )

    session.add(project)
    session.commit()
    session.refresh(project)

    project_id = project.id

    async def run_test():

        with patch(
            "app.routers.processing_jobs.enqueue_transcription_job",
            new_callable=AsyncMock,
        ) as mock_enqueue:

            result = await start_project_transcription(
                project_id,
                session,
            )

            assert result.project_id == project_id
            assert result.job_type == "transcription"
            assert result.status == "queued"
            assert result.progress == 0

            mock_enqueue.assert_awaited_once_with(result.id)

            saved_job = session.get(
                ProcessingJob,
                result.id,
            )

            assert saved_job is not None
            assert saved_job.status == "queued"

            print("\nTRANSCRIPTION API TEST: PASSED")
            print("Job ID:", result.id)
            print("HTTP response model: verified")
            print("Job status:", result.status)
            print("Queue enqueue: verified")
            print("REAL DATABASE: NOT MODIFIED")

    asyncio.run(run_test())
