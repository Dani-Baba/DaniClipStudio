# System Architecture Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | System Architecture Document |
| Version | 1.0 |
| Status | Development |
| Product | DaniClip Studio |
| Architecture Style | Local-first, layered, service-oriented modular monolith |
| Platform | Windows 10 / Windows 11 (64-bit) |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document describes the technical architecture of DaniClip Studio.

It explains the major software components, their responsibilities, communication mechanisms, data flows, processing pipeline, storage organization, and architectural constraints.

### 1.2 Scope

The architecture covers:

- Frontend application.
- Backend application.
- HTTP API.
- Database layer.
- Media processing services.
- Local AI inference.
- Background processing.
- Project storage.
- Backup and recovery.
- Windows installation and startup.

### 1.3 Architectural Principles

The application follows these principles:

1. Local-first execution.
2. Single-user operation.
3. Separation of frontend and backend responsibilities.
4. Modular backend services.
5. Persistent processing job records.
6. Local media and database storage.
7. Validation before expensive operations.
8. Preservation of original source media.
9. Separation of original transcript and editable caption data.
10. Recoverability through database backups.

---

## 2. Architecture Overview

DaniClip Studio is a local desktop-oriented application delivered through a browser-based interface.

The frontend communicates with a locally running FastAPI backend. The backend coordinates database operations, media processing, local AI inference, and background jobs.

### 2.1 High-Level Architecture

```text
+------------------------------------------------------+
|                  WINDOWS COMPUTER                    |
|                                                      |
|  +------------------------------------------------+  |
|  |              USER / WEB BROWSER                |  |
|  |                                                |  |
|  |              React Frontend                    |  |
|  |       Dashboard / Projects / Workspace         |  |
|  +-----------------------+------------------------+  |
|                          |                           |
|                    HTTP / JSON                       |
|                          |                           |
|                    /api Proxy                        |
|                          |                           |
|  +-----------------------v------------------------+  |
|  |                 FASTAPI BACKEND                |  |
|  |                                                |  |
|  |  API Routers                                   |  |
|  |  Project Services                              |  |
|  |  Processing Job Management                     |  |
|  |  Storage Services                              |  |
|  |  Database Access                               |  |
|  +----------+----------------------+--------------+  |
|             |                      |                 |
|             |                      |                 |
|  +----------v-----------+  +-------v--------------+  |
|  |    SQLITE DATABASE   |  | PROCESSING QUEUE     |  |
|  |                      |  |                      |  |
|  | Projects             |  | Download Jobs        |  |
|  | Processing Jobs      |  | Transcription Jobs   |  |
|  | Generated Clips      |  | Generation Jobs      |  |
|  | Transcripts          |  | Rerender Jobs        |  |
|  | Caption Tracks       |  +----------+-----------+  |
|  | App Settings         |             |              |
|  +----------------------+             |              |
|                                       |              |
|  +-----------------------------------v------------+  |
|  |             MEDIA PROCESSING SERVICES          |  |
|  |                                                |  |
|  |  Source Download / Metadata                    |  |
|  |  FFmpeg Audio Extraction                       |  |
|  |  Silence-Aware Audio Chunking                  |  |
|  |  Sherpa-ONNX / Parakeet ASR                    |  |
|  |  Visual Scene Analysis                         |  |
|  |  Transcript-Visual Fusion                      |  |
|  |  Highlight Detection                           |  |
|  |  Caption Rendering                             |  |
|  |  FFmpeg Clip Generation                        |  |
|  +-------------------------+----------------------+  |
|                            |                         |
|  +-------------------------v----------------------+  |
|  |              LOCAL FILE STORAGE                |  |
|  |                                                |  |
|  |  Source Videos                                 |  |
|  |  Extracted Audio                               |  |
|  |  Audio Chunks                                  |  |
|  |  Analysis Results                              |  |
|  |  Generated Clips                               |  |
|  |  Thumbnails                                    |  |
|  |  Database Backups                              |  |
|  +------------------------------------------------+  |
|                                                      |
+------------------------------------------------------+
```

### 2.2 Architecture Style

The current application is a modular monolith.

The frontend and backend are separate applications, but backend services run within one FastAPI application process.

Background jobs are handled by an internal asynchronous queue rather than an external distributed task broker.

The architecture does not currently require cloud infrastructure or a remote database.

---

## 3. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React 19 | User interface |
| Frontend Routing | React Router | Page navigation |
| Frontend Build | Vite | Development and production build |
| Styling | Tailwind CSS and application CSS | UI presentation |
| Icons | Lucide React | Interface icons |
| Backend | Python | Application logic |
| API Framework | FastAPI | HTTP endpoints |
| Validation | Pydantic | Request and data validation |
| ORM | SQLModel / SQLAlchemy | Database operations |
| Database | SQLite | Persistent records |
| Media Processing | FFmpeg | Audio and video processing |
| Media Inspection | FFprobe | Video and audio metadata |
| ASR Runtime | Sherpa-ONNX | Local speech recognition |
| ASR Model | Parakeet TDT 0.6B INT8 | Speech recognition |
| URL Processing | yt-dlp | Source metadata and downloads |
| Download Support | aria2 | Installer downloads |
| Runtime | Python and Node.js | Local application dependencies |

---

## 4. Frontend Architecture

### 4.1 Frontend Responsibilities

The frontend is responsible for:

- Displaying application pages.
- Collecting user input.
- Validating basic form values.
- Sending requests to the backend.
- Displaying projects and generated clips.
- Displaying processing progress.
- Handling user interactions.
- Displaying errors and status messages.

The frontend does not directly perform the main AI inference or FFmpeg rendering operations.

### 4.2 Frontend Structure

Main source directory:

`frontend/src/`

Important files and directories:

```text
frontend/
└── src/
    ├── App.jsx
    ├── App.css
    ├── index.css
    ├── main.jsx
    ├── navigation.js
    │
    ├── components/
    │   ├── ClipPlayerEditor.jsx
    │   ├── EmptyState.jsx
    │   ├── Header.jsx
    │   ├── PlaceholderPage.jsx
    │   ├── Sidebar.jsx
    │   └── StatusBadge.jsx
    │
    ├── hooks/
    │   └── useProjects.js
    │
    ├── layout/
    │   └── MainLayout.jsx
    │
    ├── pages/
    │   ├── Dashboard.jsx
    │   ├── NewProject.jsx
    │   ├── ProcessingWorkspace.jsx
    │   ├── MyProjects.jsx
    │   ├── ProjectDetails.jsx
    │   ├── ClipLibrary.jsx
    │   ├── ActivityHistory.jsx
    │   ├── StorageManager.jsx
    │   ├── ManualVideoEditor.jsx
    │   ├── Settings.jsx
    │   └── HelpSupport.jsx
    │
    └── services/
        └── api.js
```

This is a representative structure of the active frontend source, not an exhaustive listing of every file.

### 4.3 Routing

The application uses React Router.

Major routes include:

| Route | Page |
|---|---|
| `/` | Dashboard |
| `/new-project` | New Project |
| `/projects` | My Projects |
| `/projects/:projectId` | Project Details |
| `/projects/:projectId/processing` | Processing Workspace |
| `/projects/:projectId/edit` | Placeholder |
| `/projects/:projectId/settings` | Placeholder |
| `/editor` | Manual Video Editor prototype |
| `/clip-library` | Clip Library |
| `/activity` | Activity History |
| `/storage` | Storage Manager |
| `/settings` | Settings |
| `/help` | Help & Support |

The `/ai-viral-clips` route redirects to `/new-project`.

### 4.4 API Communication

The frontend API helper is:

`frontend/src/services/api.js`

The frontend sends requests using the `/api` prefix.

Vite development configuration proxies API requests to:

`http://127.0.0.1:8000`

The production backend also serves the built frontend through the FastAPI application.

---

## 5. Backend Architecture

### 5.1 Backend Responsibilities

The backend is responsible for:

- Exposing application APIs.
- Validating requests.
- Managing project records.
- Managing processing jobs.
- Coordinating media processing.
- Running local ASR.
- Managing generated clips.
- Managing transcripts and caption tracks.
- Managing application settings.
- Managing database backups.
- Serving the frontend production build.

### 5.2 Backend Structure

Main backend source directory:

`backend/app/`

Major logical areas:

```text
backend/
└── app/
    ├── main.py
    ├── database.py
    │
    ├── models/
    │   ├── project.py
    │   ├── project_generation_settings.py
    │   ├── processing_job.py
    │   ├── generated_clip.py
    │   ├── app_settings.py
    │   ├── original_transcript.py
    │   ├── transcript_word.py
    │   └── caption_track.py
    │
    ├── routers/
    │   ├── projects.py
    │   ├── project_settings.py
    │   ├── processing_jobs.py
    │   ├── generated_clips.py
    │   ├── app_settings.py
    │   ├── source_intake.py
    │   ├── local_upload.py
    │   ├── captions.py
    │   └── render_templates.py
    │
    └── services/
        ├── source_metadata_service.py
        ├── source_download_service.py
        ├── audio_extraction_service.py
        ├── audio_chunking_service.py
        ├── asr_inference_service.py
        ├── visual_analysis_service.py
        ├── transcript_visual_fusion_service.py
        ├── viral_moment_detection_service.py
        ├── generation_render_service.py
        ├── caption_render_service.py
        ├── processing_queue_service.py
        ├── processing_worker_service.py
        ├── storage_service.py
        ├── backup_service.py
        └── recovery_service.py
```

### 5.3 API Router Layer

Routers receive HTTP requests, validate input, invoke relevant services, and return responses.

Major router groups:

- Projects.
- Project generation settings.
- Processing jobs.
- Generated clips.
- Source intake.
- Local uploads.
- Captions.
- Application settings.
- Rendering templates.

### 5.4 Service Layer

Services contain reusable business logic and processing operations.

Routers should not duplicate complex media processing logic.

### 5.5 Database Layer

SQLModel models define the database entities.

The database session is provided through the database dependency layer.

SQLite foreign-key enforcement is enabled on database connections.

---

## 6. Local AI and Media Processing Architecture

### 6.1 Source Acquisition

The source acquisition layer supports:

- Local video upload.
- Supported online URL metadata retrieval.
- Online video downloading through yt-dlp.

Source files are validated before being accepted for processing.

### 6.2 Audio Extraction

Service:

`audio_extraction_service.py`

FFmpeg extracts the first available audio stream and converts it into:

- WAV format.
- Mono channel.
- 16 kHz sample rate.
- PCM signed 16-bit audio.

The original source video remains unchanged.

### 6.3 Audio Chunking

Service:

`audio_chunking_service.py`

Audio is divided into smaller chunks.

Current processing configuration:

| Parameter | Value |
|---|---:|
| Target chunk duration | 20 seconds |
| Minimum duration | 15 seconds |
| Maximum duration | 25 seconds |
| Sample rate | 16 kHz |
| Frame duration | 20 ms |
| Silence threshold | -35 dB |
| Minimum silence | 0.30 seconds |
| Padding | 0.10 seconds |

Chunk boundaries prefer suitable silence regions.

A manifest records chunk information and timing boundaries.

### 6.4 Speech Recognition

Service:

`asr_inference_service.py`

The system uses:

- Sherpa-ONNX.
- Parakeet TDT 0.6B INT8.
- Encoder, decoder, joiner, and token model files.

The ASR service processes audio chunks and converts model output into timestamped words.

Chunk-local timestamps are mapped back to the original source timeline.

### 6.5 Transcript Storage

The original transcript is saved separately from editable caption tracks.

The original transcript contains recognized text and metadata.

Individual transcript words contain:

- Word text.
- Word index.
- Start timestamp.
- End timestamp.
- Uncertainty information.
- Chunk association where available.

### 6.6 Visual Analysis

Service:

`visual_analysis_service.py`

The system uses FFmpeg and FFprobe to:

- Inspect video dimensions.
- Determine duration.
- Detect scene changes.
- Extract sampled frames.

Scene detection is based on visual changes rather than semantic AI understanding.

### 6.7 Transcript-Visual Fusion

Service:

`transcript_visual_fusion_service.py`

This service combines:

- Timestamped transcript words.
- Video scene information.
- Sampled frame metadata.

It creates structured timeline segments for highlight analysis.

The original transcript and visual analysis output remain separate from the fusion result.

### 6.8 Highlight Detection

Service:

`viral_moment_detection_service.py`

The current highlight detection uses heuristic evidence.

Dialogue signals include configured phrase patterns, questions, exclamations, repetition, and dialogue characteristics.

Visual evidence includes scene changes and scene strength.

The current scoring approach uses:

- Dialogue evidence: 85%.
- Visual evidence: 15%.

These scores are ranking signals, not probabilities of viral success.

Human review remains important.

### 6.9 Clip Generation

Service:

`generation_render_service.py`

The generation pipeline:

1. Loads highlight candidates.
2. Ranks available candidates.
3. Selects non-overlapping segments.
4. Retrieves original transcript words.
5. Generates caption files when captions are enabled.
6. Renders video segments using FFmpeg.
7. Saves generated clip records.
8. Updates job progress and completion status.

The currently active generation layout is Blur Background.

### 6.10 Caption Rendering

Service:

`caption_render_service.py`

Caption rendering uses ASS subtitle files.

Currently supported primary styles:

**Pop**

- Poppins ExtraBold default.
- White text.
- Orange highlight color `#FF7A00`.
- Black outline.
- Word-level timing and animation.

**Box**

- Compact black background panel.
- Word-level animation.
- Configurable typography and position.

The rendering service also contains configuration paths for other animation values. Their presence does not establish that all styles are exposed in the current UI.

---

## 7. Background Processing Architecture

### 7.1 Processing Queue

Service:

`processing_queue_service.py`

The application uses an internal asynchronous queue.

A single worker processes supported jobs sequentially.

Supported job types:

- Download.
- Transcription.
- Generation.
- Clip rerender.

Synchronous processing functions are executed through `asyncio.to_thread()`.

### 7.2 Processing Workflow

```text
                USER CREATES PROJECT
                        |
                        v
                SOURCE INTAKE
                        |
             +----------+----------+
             |                     |
          LOCAL FILE           VIDEO URL
             |                     |
             v                     v
         UPLOAD FILE          METADATA CHECK
             |                     |
             |                     v
             |                 DOWNLOAD JOB
             |                     |
             |                     v
             |                SOURCE READY
             |                     |
             +----------+----------+
                        |
                        v
                 TRANSCRIPTION JOB
                        |
                        v
                 AUDIO EXTRACTION
                        |
                        v
                  AUDIO CHUNKING
                        |
                        v
                  LOCAL PARakeet ASR
                        |
                        v
                 TRANSCRIPT STORAGE
                        |
                        v
                 VISUAL ANALYSIS
                        |
                        v
              TRANSCRIPT-VISUAL FUSION
                        |
                        v
                HIGHLIGHT DETECTION
                        |
                        v
                 GENERATION JOB
                        |
                        v
                CAPTION GENERATION
                        |
                        v
                  FFMPEG RENDERING
                        |
                        v
                GENERATED CLIPS
                        |
                        v
                  USER PREVIEW
```

### 7.3 Job Persistence

Jobs are stored in SQLite.

The queue reloads eligible queued jobs after application startup.

A successful download automatically schedules transcription.

### 7.4 Failure and Recovery

When the application starts, jobs left in the processing state are marked interrupted.

The system preserves recorded job information.

Interrupted jobs are not automatically resumed.

Eligible work must be retried manually.

---

## 8. Database Architecture

### 8.1 Database Technology

The application uses SQLite with SQLModel and SQLAlchemy.

Default database path:

`DaniClip-Data/daniclip.db`

### 8.2 Database Entities

| Entity | Purpose |
|---|---|
| Project | Project metadata and source information |
| ProjectGenerationSettings | Per-project generation configuration |
| ProcessingJob | Background job state and progress |
| GeneratedClip | Rendered clip metadata |
| AppSettings | Application key-value settings |
| OriginalTranscript | Original ASR transcript |
| TranscriptWord | Timestamped transcript words |
| CaptionTrack | Editable caption data |

### 8.3 Relationship Overview

```text
Project
  |
  +---- ProjectGenerationSettings
  |
  +---- ProcessingJob
  |          |
  |          +---- GeneratedClip
  |
  +---- GeneratedClip
  |
  +---- OriginalTranscript
             |
             +---- TranscriptWord
             |
             +---- CaptionTrack

AppSettings
  |
  +---- Application configuration
  +---- Stored rendering template configuration
```

A caption track references both its project and original transcript.

A project can have multiple processing jobs, clips, and transcript records.

### 8.4 Database Integrity

The system enables SQLite foreign-key enforcement.

Database migrations are performed during application startup.

For an existing database, an automatic backup is created before migrations.

---

## 9. File Storage Architecture

### 9.1 Data Root

The application stores persistent user data in:

`DaniClip-Data/`

### 9.2 Storage Structure

```text
DaniClip-Data/
|
+-- daniclip.db
|
+-- models/
|   +-- sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/
|
+-- projects/
|   +-- {project_id}/
|       |
|       +-- source/
|       +-- audio/
|       +-- chunks/
|       +-- temporary/
|       +-- clips/
|       +-- exports/
|       +-- analysis/
|
+-- backups/
|   +-- automatic/
|
+-- logs/
```

This is a logical representation; exact file placement within a project can vary by service.

### 9.3 Storage Principles

- Each project has a separate directory.
- Original source videos are retained independently from generated clips.
- Temporary files are kept separate from completed output.
- Analysis results are stored as structured files.
- Database backups are stored separately from the active database.
- Reinstallation should preserve the user data directory.

---

## 10. Backup and Recovery Architecture

### 10.1 Backup Service

Service:

`backup_service.py`

The backup service uses SQLite's native backup API.

### 10.2 Backup Policy

| Setting | Value |
|---|---|
| Backup interval | 24 hours |
| Maximum automatic backups | 7 |
| Backup directory | `DaniClip-Data/backups/automatic` |
| Integrity validation | Enabled |
| Foreign-key validation | Enabled |

### 10.3 Startup Sequence

The backend startup lifecycle follows this order:

1. Detect whether the database already exists.
2. Back up an existing database before schema changes.
3. Create database tables where required.
4. Run database migrations.
5. Create an initial recent backup for a new database.
6. Recover interrupted jobs.
7. Start the processing queue.
8. Start the automatic backup scheduler.

### 10.4 Shutdown Sequence

During application shutdown:

- The processing queue is instructed to stop.
- The backup scheduler task is cancelled.
- The backend completes its shutdown lifecycle.

---

## 11. Application Startup Architecture

### 11.1 Installer

Main installer entry point:

`setup.bat`

PowerShell installer:

`scripts/setup/install.ps1`

The installer prepares:

- Portable Python where required.
- Portable Node.js where required.
- FFmpeg and FFprobe.
- Backend virtual environment.
- Backend dependencies.
- Frontend dependencies.
- Production frontend build.
- Local ASR model.
- Desktop shortcut.

### 11.2 Runtime Manager

Service:

`runtime_manager.py`

The runtime manager resolves required executable paths.

It checks application-local runtime locations and can fall back to system PATH.

### 11.3 Launcher

Main launcher:

`scripts/start.bat`

The launcher:

1. Prepares the application runtime PATH.
2. Checks backend virtual environment.
3. Checks frontend production build.
4. Checks whether the application is already running.
5. Starts the backend when required.
6. Waits for backend readiness.
7. Opens the local browser interface.

### 11.4 Network Binding

The backend uses:

`127.0.0.1:8000`

The application is intended for local access.

---

## 12. Security Architecture

### 12.1 Local Network Exposure

The backend binds to loopback by default.

This reduces exposure to other network devices.

It does not replace operating-system security or browser protections.

### 12.2 URL Validation

The source metadata service validates:

- HTTP or HTTPS scheme.
- Hostname presence.
- Supported platform domain.
- Embedded credentials.
- Custom ports.

### 12.3 File Path Validation

Media-serving and project operations validate paths and reject unsafe path traversal or symlink cases where implemented.

### 12.4 Database Safety

Database backup and migration ordering reduces the risk of losing existing records during schema changes.

### 12.5 Privacy

- Media is stored locally by default.
- SQLite records are stored locally.
- Speech recognition runs through a local model.
- Online URL intake and downloading still communicate with third-party platforms.
- Initial installation requires internet access to obtain dependencies and model files.

---

## 13. Deployment Architecture

### 13.1 Deployment Model

The application is installed as a local Windows application.

The user interacts through a browser, but the backend and processing services execute locally.

### 13.2 Deployment Components

| Component | Deployment Location |
|---|---|
| Frontend production build | `frontend/dist/` |
| Backend source | `backend/app/` |
| Python environment | `backend/.venv/` |
| Portable runtimes | `Runtime/` |
| Database and user data | `DaniClip-Data/` |
| Installer | `setup.bat` and `scripts/setup/` |
| Launcher | `scripts/start.bat` |

Actual runtime locations may differ when compatible system runtimes are used.

### 13.3 Installation Independence

The installer supports different installation root directories.

The application should not depend on a fixed drive letter.

---

## 14. Architectural Limitations

The following limitations apply to the current implementation:

1. The architecture is a single-user local application.
2. The processing queue uses one worker and sequential execution.
3. There is no distributed task broker.
4. There is no cloud AI inference service.
5. Visual analysis does not perform semantic scene understanding.
6. Highlight detection uses heuristics.
7. Only Blur Background is active in the generation layout renderer.
8. The manual editor is a UI prototype.
9. Project edit and generation settings routes remain placeholders.
10. Caption-track and rendering-template backend operations are not fully integrated into the main frontend API helper.
11. Interrupted jobs require manual retry.
12. No formal performance guarantees are defined.

---

## 15. Future Architecture Considerations

Potential future architecture improvements include:

- A fully functional timeline editing subsystem.
- More rendering layouts.
- Improved processing observability.
- Better test automation.
- More advanced highlight analysis.
- Additional caption languages.
- Improved job scheduling.
- Optional cloud capabilities after the local-first roadmap is mature.

These are future considerations, not current architecture components.

---

## 16. Architecture Decision Records

Important architectural decisions should be recorded separately in:

`docs/03-system-design/adr/`

Recommended initial decision records:

| ADR | Decision |
|---|---|
| ADR-001 | Use a local-first application architecture |
| ADR-002 | Use SQLite for persistent application records |
| ADR-003 | Use FastAPI for backend APIs |
| ADR-004 | Use Sherpa-ONNX with Parakeet for local ASR |
| ADR-005 | Use an internal sequential processing queue |
| ADR-006 | Separate original transcripts from editable caption tracks |
| ADR-007 | Store project media in project-specific directories |

---

## 17. Architecture Change Management

Architecture changes should be reviewed for impact on:

- API compatibility.
- Database schema.
- Existing project data.
- Processing queue behaviour.
- Media storage.
- Runtime requirements.
- Installer compatibility.
- Privacy and security.
- Frontend integration.
- Test coverage.

Significant decisions should be documented as Architecture Decision Records.

---

**End of System Architecture Document**

*DaniClip Studio — Local-first video clipping workspace.*