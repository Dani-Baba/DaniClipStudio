# Component Design Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Component Design Document |
| Version | 1.0 |
| Status | Development |
| Related Document | System Architecture |
| Platform | Windows 10 / Windows 11 (64-bit) |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document describes the internal design of the major frontend and backend components of DaniClip Studio.

It defines:

- Component responsibilities.
- Component boundaries.
- Dependencies.
- Processing interactions.
- Data exchange.
- Error handling.
- Important implementation constraints.

### 1.2 Design Scope

This document covers the currently implemented application architecture and identifies incomplete or prototype components separately.

It does not describe future functionality as if it were already implemented.

---

## 2. Component Architecture

DaniClip Studio is organized into the following logical component groups:

1. Frontend presentation components.
2. Frontend API communication.
3. Backend API routers.
4. Backend business services.
5. Database models and session management.
6. Background processing.
7. AI and media processing.
8. Local storage and backup.
9. Runtime and installation.

### 2.1 Component Interaction

```text
USER
 |
 v
REACT FRONTEND
 |
 +-- Pages
 +-- Shared Components
 +-- Layout
 +-- Hooks
 |
 v
API SERVICE
 |
 v
FASTAPI ROUTERS
 |
 +-- Project Router
 +-- Source Intake Router
 +-- Upload Router
 +-- Processing Job Router
 +-- Clip Router
 +-- Settings Router
 +-- Caption Router
 +-- Template Router
 |
 v
BACKEND SERVICES
 |
 +-- Project Management
 +-- Source Acquisition
 +-- Processing Queue
 +-- Media Analysis
 +-- AI Inference
 +-- Clip Generation
 +-- Storage
 +-- Backup
 |
 +-------------------+
 |                   |
 v                   v
SQLITE DATABASE   LOCAL FILE SYSTEM
```

---

## 3. Frontend Components

Source root:

`frontend/src/`

### 3.1 Application Root

**File:** `App.jsx`

Responsibilities:

- Configure application routes.
- Render the main application layout.
- Check backend availability.
- Handle route-level navigation.
- Render fallback pages for unsupported routes.

Dependencies:

- React.
- React Router.
- MainLayout.
- Application pages.
- Backend API service.

### 3.2 Main Layout

**File:** `layout/MainLayout.jsx`

Responsibilities:

- Provide the shared application layout.
- Organize navigation and content areas.
- Display common application interface elements.

### 3.3 Navigation

**File:** `navigation.js`

Responsibilities:

- Define navigation entries.
- Group application sections.
- Provide route destinations and navigation labels.

### 3.4 Shared UI Components

| Component | Responsibility |
|---|---|
| `Header.jsx` | Shared application header |
| `Sidebar.jsx` | Application navigation |
| `EmptyState.jsx` | Empty content presentation |
| `StatusBadge.jsx` | Status visualization |
| `ClipPlayerEditor.jsx` | Generated clip preview and available clip-level controls |
| `PlaceholderPage.jsx` | Placeholder page presentation |

### 3.5 Frontend Hooks

**File:** `hooks/useProjects.js`

Responsibilities:

- Provide reusable project-related frontend logic.
- Support project data access and state handling.

### 3.6 Frontend Pages

| Page | File | Responsibility |
|---|---|---|
| Dashboard | `pages/Dashboard.jsx` | Application overview |
| New Project | `pages/NewProject.jsx` | Source intake and project creation |
| Processing Workspace | `pages/ProcessingWorkspace.jsx` | Processing progress and generated clip preview |
| My Projects | `pages/MyProjects.jsx` | Project listing |
| Project Details | `pages/ProjectDetails.jsx` | Project information |
| Clip Library | `pages/ClipLibrary.jsx` | Generated clip browsing |
| Activity History | `pages/ActivityHistory.jsx` | Processing activity presentation |
| Storage Manager | `pages/StorageManager.jsx` | Storage information and controls |
| Manual Video Editor | `pages/ManualVideoEditor.jsx` | Timeline editor prototype |
| Settings | `pages/Settings.jsx` | Application settings interface |
| Help & Support | `pages/HelpSupport.jsx` | User assistance |

### 3.7 Manual Video Editor Limitation

The Manual Video Editor currently provides a demonstration timeline interface.

Its selection tools, playback controls, timeline, and inspector are not a fully connected editing engine.

Actual media editing, timeline operations, export, and undo/redo functionality require further implementation.

---

## 4. Frontend API Component

**File:** `frontend/src/services/api.js`

### 4.1 Responsibilities

- Centralize HTTP requests.
- Apply the `/api` base path.
- Handle JSON request and response data.
- Support multipart form uploads.
- Convert backend errors into usable frontend error information.
- Handle empty responses such as HTTP 204.

### 4.2 Main API Operation Groups

| Operation Group | Responsibility |
|---|---|
| Backend status | Check API availability |
| Projects | Create, retrieve, update, and delete projects |
| Source intake | Retrieve URL metadata and create URL-based projects |
| Local upload | Upload source videos |
| Project settings | Retrieve and update generation settings |
| Processing jobs | Create, retrieve, update, and cancel eligible jobs |
| Transcription | Start project transcription |
| Generation | Start project clip generation |
| Transcripts | Retrieve transcript information |
| Generated clips | Retrieve, update, delete, and rerender clips |
| Application settings | Read, update, and delete application settings |

### 4.3 Integration Limitation

The backend provides caption-track and rendering-template endpoints.

However, the main frontend API helper does not currently expose all of these operations.

Backend endpoint availability must not be confused with complete frontend integration.

---

## 5. Backend API Router Components

Source directory:

`backend/app/routers/`

Routers handle HTTP requests and coordinate service operations.

### 5.1 Projects Router

**File:** `routers/projects.py`

Responsibilities:

- Create projects.
- List projects.
- Retrieve project details.
- Update project metadata.
- Delete projects.
- Provide validated source-video access.
- Provide thumbnail access.

Important behaviour:

- Rejects project deletion when active jobs exist.
- Deletes related database records through a controlled transaction.
- Uses a quarantine approach for project directory deletion.
- Validates media paths before serving files.

### 5.2 Local Upload Router

**File:** `routers/local_upload.py`

Responsibilities:

- Receive multipart video uploads.
- Validate file extension.
- Enforce the upload size limit.
- Stream upload data in chunks.
- Create project records.
- Move validated files into managed project storage.
- Generate a thumbnail on a best-effort basis.
- Clean up incomplete upload data after failure.

### 5.3 Source Intake Router

**File:** `routers/source_intake.py`

Responsibilities:

- Accept online video URLs.
- Request source metadata.
- Create URL-based projects.
- Create download processing jobs.
- Enqueue download operations.

### 5.4 Project Settings Router

**File:** `routers/project_settings.py`

Responsibilities:

- Retrieve project generation settings.
- Create or update settings.
- Validate supported values.
- Store rendering configuration data.

### 5.5 Processing Jobs Router

**File:** `routers/processing_jobs.py`

Responsibilities:

- Create processing jobs.
- Start transcription.
- Start clip generation.
- Request clip rerendering.
- List jobs.
- Retrieve job details.
- Request eligible job cancellation.
- Update permitted job information.

### 5.6 Generated Clips Router

**File:** `routers/generated_clips.py`

Responsibilities:

- List generated clips.
- Retrieve clip details.
- Create clip records through supported operations.
- Update clip metadata.
- Delete clips.
- Provide generated video access.

### 5.7 Captions Router

**File:** `routers/captions.py`

Responsibilities:

- Retrieve original transcripts.
- Retrieve timestamped transcript words.
- Create caption tracks.
- Retrieve caption tracks.
- Update caption tracks.
- Edit caption segments.
- Add and delete caption segments.

Original transcript records are maintained separately from editable caption tracks.

### 5.8 Application Settings Router

**File:** `routers/app_settings.py`

Responsibilities:

- Retrieve application settings.
- Retrieve an individual setting.
- Create or update a setting.
- Delete a setting.

### 5.9 Rendering Templates Router

**File:** `routers/render_templates.py`

Responsibilities:

- List available templates.
- Retrieve template details.
- Create custom templates.
- Update custom templates.
- Delete custom templates.
- Set the default template.

Built-in templates are protected from modification and deletion.

---

## 6. Backend Core Services

Source directory:

`backend/app/services/`

### 6.1 Source Metadata Service

**File:** `source_metadata_service.py`

Responsibilities:

- Validate supported URL formats.
- Validate hostnames.
- Retrieve source metadata through yt-dlp.
- Reject unsupported or invalid sources.
- Reject playlist requests.

Output includes available source metadata such as title, duration, uploader, and URL.

### 6.2 Source Download Service

**File:** `source_download_service.py`

Responsibilities:

- Download supported source videos.
- Configure yt-dlp and FFmpeg.
- Apply requested download quality.
- Track download progress.
- Support eligible cancellation.
- Validate downloaded media.
- Move successful downloads into project storage.
- Create a transcription job after successful download.

### 6.3 Audio Extraction Service

**File:** `audio_extraction_service.py`

Responsibilities:

- Resolve FFmpeg executable.
- Extract audio from source media.
- Convert audio to mono 16 kHz WAV.
- Validate extracted output.
- Remove invalid partial output after failure.

The original source video is not modified.

### 6.4 Audio Chunking Service

**File:** `audio_chunking_service.py`

Responsibilities:

- Load extracted audio.
- Detect suitable silence boundaries.
- Create smaller WAV chunks.
- Generate a chunk manifest.
- Validate timing coverage.
- Publish validated chunk output.

The service uses temporary staging and controlled directory replacement to reduce the risk of publishing incomplete chunk data.

### 6.5 ASR Inference Service

**File:** `asr_inference_service.py`

Responsibilities:

- Validate local model files.
- Create a Sherpa-ONNX recognizer.
- Load audio chunks.
- Perform local speech recognition.
- Convert token output into timestamped words.
- Map chunk timestamps to the original timeline.
- Produce transcript text and processing metadata.

The service performs inference and prepares the result. Database persistence is handled separately.

### 6.6 Transcript Service

**File:** `transcript_service.py`

Responsibilities:

- Validate transcript input.
- Validate word timing.
- Validate word ordering and indexes.
- Save original transcript records.
- Save individual transcript word records.
- Maintain transactional behaviour.

### 6.7 Visual Analysis Service

**File:** `visual_analysis_service.py`

Responsibilities:

- Inspect source video properties.
- Detect scene changes through FFmpeg.
- Extract sampled frames.
- Cluster nearby scene detections.
- Save structured visual analysis output.

It does not provide semantic AI interpretation of video frames.

### 6.8 Transcript-Visual Fusion Service

**File:** `transcript_visual_fusion_service.py`

Responsibilities:

- Read visual analysis data.
- Read completed original transcript data.
- Validate source timeline consistency.
- Combine transcript and visual information.
- Generate structured timeline segments.

Original source analysis data remains separate.

### 6.9 Viral Moment Detection Service

**File:** `viral_moment_detection_service.py`

Responsibilities:

- Read fused transcript and visual data.
- Calculate dialogue evidence scores.
- Calculate available visual evidence scores.
- Generate potential highlight candidates.
- Rank candidate segments.
- Filter low-evidence candidates.
- Reduce excessive candidate overlap.
- Save structured candidate results.

The service uses heuristics rather than a trained virality prediction model.

### 6.10 Caption Rendering Service

**File:** `caption_render_service.py`

Responsibilities:

- Normalize caption configuration.
- Generate ASS subtitle files.
- Apply Pop and Box animation settings.
- Apply typography and colors.
- Handle word-level timestamps.
- Clip subtitle timing to the rendered segment.
- Position captions.

### 6.11 Generation Render Service

**File:** `generation_render_service.py`

Responsibilities:

- Validate generation jobs.
- Load project settings.
- Retrieve highlight candidates.
- Select suitable clip segments.
- Build subtitle files.
- Render video clips through FFmpeg.
- Create generated clip database records.
- Update job progress.
- Handle individual clip rerendering.
- Clean up incomplete render output.

Current generation layout behaviour is limited to Blur Background.

### 6.12 Render Configuration Services

Important files:

- `render_config_resolver.py`
- `render_preset_service.py`
- `render_template_storage_service.py`

Responsibilities:

- Resolve built-in and custom rendering templates.
- Validate rendering configuration.
- Apply project-specific settings.
- Store custom template information.
- Maintain the default template selection.

Template configuration availability does not guarantee that every configured layout is supported by the active rendering engine.

---

## 7. Background Processing Components

### 7.1 Processing Queue Service

**File:** `processing_queue_service.py`

Responsibilities:

- Maintain an internal asynchronous queue.
- Start a single queue worker.
- Dispatch supported job types.
- Prevent duplicate enqueueing in the current in-memory queue.
- Reload queued jobs after application startup.
- Coordinate shutdown.

Supported job types:

- Download.
- Transcription.
- Generation.
- Clip rerender.

### 7.2 Processing Worker Service

**File:** `processing_worker_service.py`

Responsibilities:

- Execute transcription workflows.
- Coordinate audio extraction.
- Coordinate audio chunking.
- Run ASR inference.
- Persist original transcript results.
- Run visual analysis.
- Run transcript-visual fusion.
- Update processing progress and status.

### 7.3 Recovery Service

**File:** `recovery_service.py`

Responsibilities:

- Identify jobs left in the processing state.
- Mark them as interrupted.
- Record interruption time.
- Preserve existing progress information.

It does not automatically resume interrupted jobs.

---

## 8. Database Components

Source directory:

`backend/app/models/`

| Model | Responsibility |
|---|---|
| `Project` | Project and source metadata |
| `ProjectGenerationSettings` | Per-project generation settings |
| `ProcessingJob` | Job state, progress, and errors |
| `GeneratedClip` | Generated clip information |
| `AppSettings` | Application configuration values |
| `OriginalTranscript` | Original ASR transcript |
| `TranscriptWord` | Word-level transcript timing |
| `CaptionTrack` | Editable caption data |

### 8.1 Database Session Component

**File:** `backend/app/database.py`

Responsibilities:

- Define the application data directory.
- Configure the SQLite database engine.
- Enable foreign-key enforcement.
- Provide database sessions.

Database path:

`DaniClip-Data/daniclip.db`

---

## 9. Storage Components

### 9.1 Storage Service

**File:** `storage_service.py`

Responsibilities:

- Resolve project storage directories.
- Create project folders.
- Provide paths for source videos.
- Provide paths for extracted audio.
- Provide paths for audio chunks.
- Provide temporary directories.
- Provide clip and export directories.

### 9.2 Project Storage Structure

```text
DaniClip-Data/
|
+-- daniclip.db
|
+-- models/
|
+-- projects/
|   +-- {project_id}/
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

### 9.3 Thumbnail Service

**File:** `project_thumbnail_service.py`

Responsibilities:

- Generate project thumbnails through FFmpeg.
- Validate source media paths.
- Extract a representative frame.
- Save the thumbnail using temporary output and replacement.
- Treat thumbnail failure as non-fatal to the main upload or download operation.

---

## 10. Backup Component

**File:** `backup_service.py`

Responsibilities:

- Create SQLite backups.
- Verify backup integrity.
- Check foreign-key consistency.
- Maintain automatic backup retention.
- Schedule recurring backups.

Current policy:

| Setting | Value |
|---|---|
| Backup interval | 24 hours |
| Maximum automatic backups | 7 |
| Storage | `DaniClip-Data/backups/automatic` |

---

## 11. Runtime Management Components

### 11.1 Runtime Manager

**File:** `runtime_manager.py`

Responsibilities:

- Resolve Python executable.
- Resolve FFmpeg executable.
- Resolve FFprobe executable.
- Resolve Node.js executable.
- Check runtime availability.
- Retrieve runtime version information.

The manager supports portable application runtime paths and system PATH fallbacks.

### 11.2 Installer

**Files:**

- `setup.bat`
- `scripts/setup/install.ps1`

Responsibilities:

- Detect installation root.
- Prepare required runtime dependencies.
- Prepare backend environment.
- Install backend packages.
- Install frontend packages.
- Build frontend assets.
- Download and validate the ASR model.
- Create the desktop shortcut.

### 11.3 Launcher

**File:** `scripts/start.bat`

Responsibilities:

- Prepare runtime PATH.
- Validate required application files.
- Start the backend.
- Check backend readiness.
- Open the local browser interface.
- Reuse an already-running DaniClip instance where appropriate.

---

## 12. Component Dependency Overview

| Component | Depends On |
|---|---|
| Frontend pages | Shared components, hooks, API service |
| Frontend API service | Backend HTTP endpoints |
| API routers | Database sessions and backend services |
| Source download service | yt-dlp, FFmpeg, Node.js, storage |
| Audio extraction service | FFmpeg, runtime manager, storage |
| Audio chunking service | NumPy, SoundFile, storage |
| ASR inference service | Sherpa-ONNX, Parakeet model, audio chunks |
| Transcript service | SQLModel session and transcript models |
| Visual analysis service | FFmpeg, FFprobe |
| Fusion service | Transcript records and visual analysis files |
| Highlight detection | Fusion output |
| Caption rendering | Caption configuration and transcript timing |
| Generation renderer | FFmpeg, candidate results, transcript words, storage |
| Processing queue | Worker functions and job records |
| Backup service | SQLite engine and backup storage |
| Recovery service | Processing job model |

---

## 13. Error Handling and Component Boundaries

### 13.1 Validation

Input validation should happen before expensive processing.

Examples:

- Unsupported upload extensions.
- Invalid URLs.
- Missing source files.
- Invalid model files.
- Invalid chunk manifests.
- Invalid transcript timestamps.
- Unsafe project file paths.
- Unsupported rendering configuration.

### 13.2 Processing Failures

Processing services should:

- Return or raise useful errors.
- Avoid leaving invalid output as completed output.
- Clean up temporary files where possible.
- Preserve valid original data.
- Allow the job layer to record failure status.

### 13.3 Database Failures

Database-changing operations should use controlled transactions.

Operations that affect multiple related records should avoid leaving inconsistent partial data.

### 13.4 Service Independence

Media processing logic should remain in service modules rather than being duplicated in API routers or frontend components.

---

## 14. Component Testing Strategy

| Component Group | Recommended Verification |
|---|---|
| Frontend components | UI and interaction tests |
| API routers | API request/response tests |
| Project services | Database integration tests |
| Source intake | URL validation and download tests |
| Audio extraction | Sample media validation |
| Audio chunking | Manifest and timing tests |
| ASR inference | Known audio sample tests |
| Transcript service | Data validation and persistence tests |
| Visual analysis | Scene detection and frame extraction tests |
| Fusion service | Timeline consistency tests |
| Highlight detection | Candidate ranking and boundary tests |
| Caption rendering | ASS output and rendered media inspection |
| Generation renderer | End-to-end FFmpeg output validation |
| Processing queue | Job lifecycle and recovery tests |
| Backup service | Integrity and foreign-key verification |
| Installer | Fresh Windows installation tests |

These are recommended test activities. Their inclusion does not imply that automated tests already exist.

---

## 15. Known Component Limitations

1. Manual Video Editor is a prototype.
2. Project edit and generation settings routes are placeholders.
3. Caption-track operations are not fully integrated into the main frontend API helper.
4. Rendering-template operations are not fully integrated into the main frontend API helper.
5. Only Blur Background is active in the generation layout renderer.
6. Visual analysis does not semantically understand sampled frames.
7. Highlight detection is heuristic.
8. Interrupted jobs require manual retry.
9. The processing queue uses a single worker.
10. Automated regression coverage remains incomplete.

---

## 16. Future Component Development

Potential components for future implementation:

- Functional timeline editing engine.
- Timeline media management.
- Clip trimming and splitting operations.
- Functional undo and redo system.
- Expanded rendering layout engines.
- Integrated caption-track editor.
- Integrated rendering-template management interface.
- Improved processing diagnostics.
- Additional automated component tests.

Future components must be reviewed against the existing architecture before integration.

---

## 17. Change Management

Component changes should be reviewed for:

- Existing dependencies.
- API compatibility.
- Database impact.
- Storage impact.
- Processing behaviour.
- Error handling.
- Performance.
- Privacy.
- Installer compatibility.
- Test coverage.

When a component is renamed, moved, or replaced, update the architecture documentation and requirements traceability matrix.

---

**End of Component Design Document**

*DaniClip Studio — Local-first video clipping workspace.*