
import asyncio
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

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


with Session(test_engine) as session:

    no_source_project = Project(
        name="No Source Project",
        source_type="youtube",
        source_url="https://www.youtube.com/watch?v=test",
        status="created",
    )

    missing_file_project = Project(
        name="Missing File Project",
        source_type="local",
        source_path=str(
            Path("missing_test_video.mp4").resolve()
        ),
        status="created",
    )

    session.add(no_source_project)
    session.add(missing_file_project)
    session.commit()

    session.refresh(no_source_project)
    session.refresh(missing_file_project)

    no_source_id = no_source_project.id
    missing_file_id = missing_file_project.id

    async def run_test():

        # Test 1: Missing project.
        try:
            await start_project_transcription(
                999999,
                session,
            )
            raise AssertionError(
                "Missing project was accepted."
            )

        except HTTPException as exc:
            assert exc.status_code == 404
            print("MISSING PROJECT TEST: PASSED")

        # Test 2: Project without local source.
        try:
            await start_project_transcription(
                no_source_id,
                session,
            )
            raise AssertionError(
                "Project without source was accepted."
            )

        except HTTPException as exc:
            assert exc.status_code == 400
            print("NO SOURCE TEST: PASSED")

        # Test 3: Missing video file.
        try:
            await start_project_transcription(
                missing_file_id,
                session,
            )
            raise AssertionError(
                "Missing video file was accepted."
            )

        except HTTPException as exc:
            assert exc.status_code == 400
            print("MISSING VIDEO TEST: PASSED")

        # Verify no processing jobs were created.
        jobs = session.exec(
            select(ProcessingJob)
        ).all()

        assert len(jobs) == 0

        print("\nTRANSCRIPTION FAILURE TESTS: PASSED")
        print("Unexpected jobs created:", len(jobs))
        print("REAL DATABASE: NOT MODIFIED")


    asyncio.run(run_test())
