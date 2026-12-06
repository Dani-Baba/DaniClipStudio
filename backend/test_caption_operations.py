
import os
import sqlite3

from app.main import app
from sqlmodel import Session, create_engine

from app.services.transcript_service import save_original_transcript
from app.services.caption_track_service import (
    create_caption_track,
    edit_caption_segment,
    add_caption_segment,
    delete_caption_segment,
    get_caption_track,
)

db_path = "../DaniClip-Data/caption_operations_test.db"

if os.path.exists(db_path):
    os.remove(db_path)

source = sqlite3.connect("../DaniClip-Data/daniclip.db")
destination = sqlite3.connect(db_path)
source.backup(destination)
destination.close()
source.close()

engine = create_engine("sqlite:///" + db_path)

try:
    with Session(engine) as session:
        transcript = save_original_transcript(
            session,
            project_id=1,
            audio_duration=10.0,
            full_text="Hello world",
            words=[
                {
                    "word": "Hello",
                    "start_time": 0.2,
                    "end_time": 0.8,
                },
                {
                    "word": "world",
                    "start_time": 1.0,
                    "end_time": 1.5,
                },
            ],
        )

        original_text = transcript.full_text

        track = create_caption_track(
            session,
            project_id=1,
            transcript_id=transcript.id,
            segments=[
                {
                    "id": "caption_001",
                    "text": "Hello",
                    "start_time": 0.2,
                    "end_time": 0.8,
                },
                {
                    "id": "caption_002",
                    "text": "world",
                    "start_time": 1.0,
                    "end_time": 1.5,
                },
            ],
        )

        print("INITIAL REVISION:", track.revision)
        assert track.revision == 1

        edit_caption_segment(
            session,
            track_id=track.id,
            caption_id="caption_001",
            text="Hello everyone!",
            start_time=0.3,
            end_time=1.2,
        )

        result = get_caption_track(session, track.id)

        assert result["revision"] == 2
        assert result["captions"][0]["text"] == "Hello everyone!"
        assert result["captions"][0]["is_edited"] is True

        print("INDIVIDUAL EDIT: PASSED")
        print("REVISION AFTER EDIT:", result["revision"])

        add_caption_segment(
            session,
            track_id=track.id,
            text="Welcome!",
            start_time=2.0,
            end_time=2.8,
        )

        result = get_caption_track(session, track.id)

        assert result["revision"] == 3
        assert len(result["captions"]) == 3

        added = next(
            item for item in result["captions"]
            if item["text"] == "Welcome!"
        )

        assert added["is_added"] is True
        print("ADD CAPTION: PASSED")
        print("REVISION AFTER ADD:", result["revision"])

        delete_caption_segment(
            session,
            track_id=track.id,
            caption_id="caption_002",
        )

        result = get_caption_track(session, track.id)

        assert result["revision"] == 4
        assert len(result["captions"]) == 2
        assert all(
            item["id"] != "caption_002"
            for item in result["captions"]
        )

        print("DELETE CAPTION: PASSED")
        print("REVISION AFTER DELETE:", result["revision"])

        unchanged = (
            session.get(type(transcript), transcript.id).full_text
            == original_text
        )

        assert unchanged

        print("ORIGINAL TRANSCRIPT UNCHANGED:", unchanged)
        print("ALL CAPTION OPERATIONS: PASSED")

finally:
    engine.dispose()

    if os.path.exists(db_path):
        os.remove(db_path)

    print("TEMP DATABASE CLEANED")
