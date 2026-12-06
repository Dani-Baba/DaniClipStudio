
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.database import get_session
from app.models.project import Project
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord
from app.models.caption_track import CaptionTrack

from app.services.caption_track_service import (
    create_caption_track,
    update_caption_track,
    edit_caption_segment,
    add_caption_segment,
    delete_caption_segment,
    get_caption_track,
)


router = APIRouter(
    prefix="/captions",
    tags=["Captions"]
)


# Request schemas

class CaptionTrackCreate(BaseModel):
    project_id: int = Field(gt=0)
    transcript_id: int = Field(gt=0)
    language: str = "en"
    track_name: str = "Default Captions"
    segments: List[Dict[str, Any]] = Field(default_factory=list)
    style_data: Dict[str, Any] = Field(default_factory=dict)


class CaptionTrackUpdate(BaseModel):
    segments: List[Dict[str, Any]]
    style_data: Optional[Dict[str, Any]] = None


class CaptionSegmentUpdate(BaseModel):
    text: Optional[str] = None
    start_time: Optional[float] = Field(default=None, ge=0)
    end_time: Optional[float] = Field(default=None, ge=0)


class CaptionSegmentCreate(BaseModel):
    text: str
    start_time: float = Field(ge=0)
    end_time: float = Field(gt=0)


# Original transcript endpoints (read-only)

@router.get("/transcripts/{transcript_id}")
def get_original_transcript(
    transcript_id: int,
    session: Session = Depends(get_session)
):
    transcript = session.get(
        OriginalTranscript,
        transcript_id
    )

    if transcript is None:
        raise HTTPException(
            status_code=404,
            detail="Original transcript not found"
        )

    words = session.exec(
        select(TranscriptWord)
        .where(
            TranscriptWord.transcript_id == transcript_id
        )
        .order_by(TranscriptWord.word_index)
    ).all()

    return {
        "id": transcript.id,
        "project_id": transcript.project_id,
        "job_id": transcript.job_id,
        "language": transcript.language,
        "engine": transcript.engine,
        "model_name": transcript.model_name,
        "model_version": transcript.model_version,
        "audio_duration": transcript.audio_duration,
        "full_text": transcript.full_text,
        "status": transcript.status,
        "created_at": transcript.created_at,
        "words": [
            {
                "id": word.id,
                "word_index": word.word_index,
                "word": word.word,
                "start_time": word.start_time,
                "end_time": word.end_time,
                "is_uncertain": word.is_uncertain,
                "uncertainty_reason": word.uncertainty_reason,
                "chunk_index": word.chunk_index,
            }
            for word in words
        ],
    }


@router.get("/projects/{project_id}/transcripts")
def get_project_transcripts(
    project_id: int,
    session: Session = Depends(get_session)
):
    project = session.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    transcripts = session.exec(
        select(OriginalTranscript)
        .where(OriginalTranscript.project_id == project_id)
        .order_by(OriginalTranscript.id.desc())
    ).all()

    return transcripts


# Caption track endpoints

@router.post(
    "/tracks/",
    status_code=status.HTTP_201_CREATED
)
def create_track(
    data: CaptionTrackCreate,
    session: Session = Depends(get_session)
):
    project = session.get(Project, data.project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    transcript = session.get(
        OriginalTranscript,
        data.transcript_id
    )

    if transcript is None:
        raise HTTPException(
            status_code=404,
            detail="Original transcript not found"
        )

    if transcript.project_id != data.project_id:
        raise HTTPException(
            status_code=400,
            detail="Transcript does not belong to this project"
        )

    try:
        track = create_caption_track(
            session,
            project_id=data.project_id,
            transcript_id=data.transcript_id,
            segments=data.segments,
            language=data.language,
            track_name=data.track_name,
            style_data=data.style_data,
        )

        return get_caption_track(session, track.id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@router.get("/projects/{project_id}/tracks")
def get_project_tracks(
    project_id: int,
    session: Session = Depends(get_session)
):
    project = session.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    tracks = session.exec(
        select(CaptionTrack)
        .where(CaptionTrack.project_id == project_id)
        .order_by(CaptionTrack.id.desc())
    ).all()

    return [
        get_caption_track(session, track.id)
        for track in tracks
    ]


@router.get("/tracks/{track_id}")
def get_track(
    track_id: int,
    session: Session = Depends(get_session)
):
    track = get_caption_track(session, track_id)

    if track is None:
        raise HTTPException(
            status_code=404,
            detail="Caption track not found"
        )

    return track


@router.patch("/tracks/{track_id}")
def update_track(
    track_id: int,
    data: CaptionTrackUpdate,
    session: Session = Depends(get_session)
):
    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise HTTPException(
            status_code=404,
            detail="Caption track not found"
        )

    try:
        update_caption_track(
            session,
            track_id=track_id,
            segments=data.segments,
            style_data=data.style_data,
        )

        return get_caption_track(session, track_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@router.patch("/tracks/{track_id}/segments/{caption_id}")
def update_segment(
    track_id: int,
    caption_id: str,
    data: CaptionSegmentUpdate,
    session: Session = Depends(get_session)
):
    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise HTTPException(
            status_code=404,
            detail="Caption track not found"
        )

    try:
        edit_caption_segment(
            session,
            track_id=track_id,
            caption_id=caption_id,
            text=data.text,
            start_time=data.start_time,
            end_time=data.end_time,
        )

        return get_caption_track(session, track_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@router.post(
    "/tracks/{track_id}/segments",
    status_code=status.HTTP_201_CREATED
)
def create_segment(
    track_id: int,
    data: CaptionSegmentCreate,
    session: Session = Depends(get_session)
):
    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise HTTPException(
            status_code=404,
            detail="Caption track not found"
        )

    try:
        add_caption_segment(
            session,
            track_id=track_id,
            text=data.text,
            start_time=data.start_time,
            end_time=data.end_time,
        )

        return get_caption_track(session, track_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@router.delete(
    "/tracks/{track_id}/segments/{caption_id}"
)
def remove_segment(
    track_id: int,
    caption_id: str,
    session: Session = Depends(get_session)
):
    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise HTTPException(
            status_code=404,
            detail="Caption track not found"
        )

    try:
        delete_caption_segment(
            session,
            track_id=track_id,
            caption_id=caption_id,
        )

        return get_caption_track(session, track_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )
