# Software Requirements Specification (SRS)

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Software Requirements Specification |
| Document Version | 1.0 |
| Product Version | 0.1.0 (Backend API) |
| Status | Development |
| Platform | Windows 10 / Windows 11 (64-bit) |
| Architecture | Local-first, single-user |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document specifies the functional and non-functional software requirements for DaniClip Studio.

It defines expected system behaviour, interfaces, data handling, processing workflows, constraints, and acceptance conditions. It is intended for development, testing, maintenance, and future enhancement.

### 1.2 Scope

DaniClip Studio is a local-first video clipping application. It accepts supported local video files and supported online video URLs, analyzes source content, identifies potential highlight segments, and renders short-form video clips.

The application consists of:

- React-based frontend.
- FastAPI backend.
- SQLite database.
- Local media processing services.
- Local Parakeet speech recognition model.
- FFmpeg and FFprobe.
- Background processing queue.
- Windows installer and launcher.

### 1.3 Intended Audience

- Software developers.
- Software testers.
- Project maintainers.
- Product stakeholders.
- Future contributors.

### 1.4 Definitions and Abbreviations

| Term | Definition |
|---|---|
| ASR | Automatic Speech Recognition |
| API | Application Programming Interface |
| DB | Database |
| FFmpeg | Multimedia processing framework |
| FFprobe | Media inspection utility |
| UI | User Interface |
| UX | User Experience |
| PRD | Product Requirements Document |
| SRS | Software Requirements Specification |
| TDT | Token and Duration Transducer |
| SQLite | Embedded relational database |
| Job | A unit of background processing |
| Transcript | Recognized speech text with timing information |
| Caption Track | Editable caption data associated with a transcript |
| Highlight Candidate | A potentially useful video segment identified by analysis |

### 1.5 Reference Documents

- `README.md`
- `README.txt`
- `docs/DATABASE_FOUNDATION.md`
- `docs/01-planning/PRODUCT_REQUIREMENTS_DOCUMENT.md`

The requirements structure is informed by common software requirements engineering practices, including ISO/IEC/IEEE 29148. This document does not claim formal standards compliance.

---

## 2. Overall Description

### 2.1 Product Perspective

DaniClip Studio is a standalone local application.

The frontend communicates with the backend through HTTP requests using the `/api` prefix. The backend manages application operations, database access, background jobs, media processing, and local file storage.

The backend binds to the loopback interface at `127.0.0.1:8000`.

### 2.2 Product Functions

The system provides the following major functions:

1. Source video intake.
2. Project creation and management.
3. Video metadata retrieval.
4. Source downloading.
5. Audio extraction.
6. Silence-aware audio chunking.
7. Local speech recognition.
8. Word-level transcript storage.
9. Video scene analysis.
10. Transcript-visual fusion.
11. Highlight candidate detection.
12. Automatic clip generation.
13. Caption rendering.
14. Generated clip management.
15. Processing job management.
16. Rendering template management.
17. Application settings management.
18. Local storage management.
19. Database backup and recovery.
20. Installation and application startup.

### 2.3 User Classes

**Local Application User**

The primary user operates the application through its browser-based interface.

The current system is designed for one local user. It does not provide account registration, login, or multi-user authorization.

**Developer / Maintainer**

The developer manages source code, dependencies, configuration, database structure, processing services, installation, and maintenance.

### 2.4 Operating Environment

| Component | Requirement |
|---|---|
| Operating System | Windows 10 / Windows 11, 64-bit |
| Frontend | React |
| Frontend Build Tool | Vite |
| Backend | Python and FastAPI |
| Database | SQLite |
| ORM | SQLModel / SQLAlchemy |
| Media Processing | FFmpeg / FFprobe |
| Speech Recognition | Sherpa-ONNX |
| ASR Model | Parakeet TDT 0.6B INT8 |
| Online Source Handling | yt-dlp |
| Runtime | Python and Node.js |

Actual processing performance depends on machine hardware and source media.

### 2.5 Design and Implementation Constraints

- The application must operate locally.
- The current release targets Windows 64-bit.
- The backend must use the local SQLite database.
- Speech recognition must use the configured local model.
- Media processing must use validated FFmpeg operations.
- Project media must remain within managed storage directories.
- The system must preserve user data during normal reinstall operations.
- The system must not require Windows Package Manager for installation.

### 2.6 Assumptions and Dependencies

- Required runtime downloads are available during initial installation.
- Supported source websites remain accessible.
- Source videos use codecs supported by the installed FFmpeg build.
- Sufficient disk space is available.
- The user has permission to process the supplied media.

---

## 3. System Architecture Requirements

### SYS-01: Frontend

The system shall provide a React-based graphical interface.

### SYS-02: Backend

The system shall provide a FastAPI backend for application operations.

### SYS-03: Local Communication

The frontend shall communicate with the backend using the configured `/api` interface.

### SYS-04: Local Binding

The backend shall bind to `127.0.0.1` rather than exposing the application on all network interfaces by default.

### SYS-05: Database

The system shall use SQLite for persistent application records.

### SYS-06: Media Storage

The system shall store source and generated media in local project-specific directories.

### SYS-07: Background Processing

The system shall execute supported processing jobs through a background queue.

### SYS-08: Runtime Resolution

The application shall support project-local runtime executables and validated system PATH fallbacks.

---

## 4. Functional Requirements

Priority definitions:

- **High:** Required for the current core workflow.
- **Medium:** Supporting functionality.
- **Future:** Not fully implemented or not integrated yet.

### 4.1 Source Intake

| ID | Requirement | Priority |
|---|---|---|
| FR-SRC-001 | The system shall accept supported local video uploads. | High |
| FR-SRC-002 | The system shall validate uploaded file extensions. | High |
| FR-SRC-003 | The system shall enforce a 5 GB upload size limit. | High |
| FR-SRC-004 | The system shall accept supported online video URLs. | High |
| FR-SRC-005 | The system shall validate URL scheme, hostname, and supported platform. | High |
| FR-SRC-006 | The system shall retrieve source metadata without downloading the complete video. | High |
| FR-SRC-007 | The system shall reject playlist or multi-video source requests. | High |
| FR-SRC-008 | The system shall support configured download quality selections of 480p, 720p, and 1080p. | High |
| FR-SRC-009 | The system shall report download progress and errors. | High |
| FR-SRC-010 | The system shall support cancellation of eligible download jobs. | Medium |

Supported upload extensions:

`MP4`, `MOV`, `MKV`, `WEBM`, `M4V`, `AVI`.

Supported URL platform domains include:

- YouTube.
- Twitch.
- Kick.
- Facebook.
- Instagram.
- TikTok.

Actual availability may depend on platform restrictions and yt-dlp compatibility.

### 4.2 Project Management

| ID | Requirement | Priority |
|---|---|---|
| FR-PRJ-001 | The system shall create projects. | High |
| FR-PRJ-002 | The system shall list projects. | High |
| FR-PRJ-003 | The system shall retrieve project details. | High |
| FR-PRJ-004 | The system shall update project metadata. | High |
| FR-PRJ-005 | The system shall delete eligible projects. | High |
| FR-PRJ-006 | The system shall prevent deletion while active jobs exist. | High |
| FR-PRJ-007 | The system shall provide project source video access through validated paths. | High |
| FR-PRJ-008 | The system shall provide project thumbnail access. | Medium |

### 4.3 Generation Settings

| ID | Requirement | Priority |
|---|---|---|
| FR-SET-001 | The system shall store project generation settings. | High |
| FR-SET-002 | The system shall support clip durations of 15–30, 30–60, and 60–90 seconds. | High |
| FR-SET-003 | The system shall support clip counts of 3, 5, and 10. | High |
| FR-SET-004 | The system shall support aspect ratios 9:16, 16:9, and 1:1. | High |
| FR-SET-005 | The system shall support English caption language in the current workflow. | High |
| FR-SET-006 | The system shall allow captions to be enabled or disabled. | High |
| FR-SET-007 | The system shall support Pop and Box caption styles in the current interface. | High |
| FR-SET-008 | The system shall store title, description, and tag generation preferences. | Medium |
| FR-SET-009 | The system shall validate supported setting values. | High |

### 4.4 Audio Processing

| ID | Requirement | Priority |
|---|---|---|
| FR-AUD-001 | The system shall extract audio from the source video. | High |
| FR-AUD-002 | Audio extraction shall use FFmpeg. | High |
| FR-AUD-003 | Extracted audio shall be mono and sampled at 16 kHz. | High |
| FR-AUD-004 | The system shall validate extracted audio properties. | High |
| FR-AUD-005 | The system shall divide audio into manageable chunks. | High |
| FR-AUD-006 | Chunk boundaries should prefer suitable silence regions. | High |
| FR-AUD-007 | The system shall validate chunk coverage and timing. | High |
| FR-AUD-008 | The system shall preserve the original source video. | High |

### 4.5 Speech Recognition and Transcript

| ID | Requirement | Priority |
|---|---|---|
| FR-ASR-001 | The system shall use Sherpa-ONNX for local ASR inference. | High |
| FR-ASR-002 | The system shall use the configured Parakeet TDT 0.6B INT8 model. | High |
| FR-ASR-003 | The system shall validate model files before inference. | High |
| FR-ASR-004 | The system shall generate recognized speech text. | High |
| FR-ASR-005 | The system shall preserve word-level timestamps. | High |
| FR-ASR-006 | The system shall preserve original transcript data separately. | High |
| FR-ASR-007 | The system shall associate transcript records with their project. | High |
| FR-ASR-008 | The system shall store transcript processing metadata. | Medium |
| FR-ASR-009 | The system shall validate timestamp values and word ordering. | High |

### 4.6 Visual Analysis

| ID | Requirement | Priority |
|---|---|---|
| FR-VIS-001 | The system shall inspect source video metadata. | High |
| FR-VIS-002 | The system shall detect scene changes using FFmpeg. | High |
| FR-VIS-003 | The system shall extract sampled video frames. | High |
| FR-VIS-004 | The system shall store structured visual analysis results. | High |
| FR-VIS-005 | The system shall associate visual events with the source timeline. | High |
| FR-VIS-006 | The system shall not claim semantic understanding of sampled frames. | High |

### 4.7 Transcript-Visual Fusion and Highlight Detection

| ID | Requirement | Priority |
|---|---|---|
| FR-HL-001 | The system shall combine transcript timing and visual analysis. | High |
| FR-HL-002 | The system shall create structured timeline segments. | High |
| FR-HL-003 | The system shall calculate heuristic dialogue evidence scores. | High |
| FR-HL-004 | The system shall incorporate available visual scene evidence. | High |
| FR-HL-005 | The system shall rank potential highlight candidates. | High |
| FR-HL-006 | The system shall filter candidates with insufficient evidence. | High |
| FR-HL-007 | The system shall avoid selecting overlapping clips where possible. | High |
| FR-HL-008 | The system shall preserve candidate timing and evidence metadata. | Medium |
| FR-HL-009 | The system shall not describe heuristic scores as guaranteed virality probabilities. | High |

### 4.8 Clip Generation and Rendering

| ID | Requirement | Priority |
|---|---|---|
| FR-REN-001 | The system shall create generation jobs for eligible projects. | High |
| FR-REN-002 | The system shall select non-overlapping highlight candidates. | High |
| FR-REN-003 | The system shall render selected segments using FFmpeg. | High |
| FR-REN-004 | The system shall preserve generated clip metadata. | High |
| FR-REN-005 | The system shall support configured aspect ratios. | High |
| FR-REN-006 | The current active generation layout shall be Blur Background. | High |
| FR-REN-007 | The system shall support Pop caption rendering. | High |
| FR-REN-008 | The system shall support Box caption rendering. | High |
| FR-REN-009 | The system shall support individual clip rerender operations. | Medium |
| FR-REN-010 | The system shall clean up incomplete temporary render output after failure. | High |
| FR-REN-011 | The system shall update clip records after successful rerendering. | Medium |

Note: Although additional layout and rendering preset configurations exist, they are not all implemented in the active generation renderer.

### 4.9 Caption Track Management

| ID | Requirement | Priority |
|---|---|---|
| FR-CAP-001 | The system shall store original transcript records separately from editable caption tracks. | High |
| FR-CAP-002 | The system shall associate caption tracks with a project and transcript. | High |
| FR-CAP-003 | The system shall validate caption segment text and timing. | High |
| FR-CAP-004 | The system shall support caption segment editing in the backend. | Medium |
| FR-CAP-005 | The system shall support adding and deleting caption segments in the backend. | Medium |
| FR-CAP-006 | The system shall increment the caption track revision after modifications. | Medium |

The caption-track backend operations exist, but the current frontend API helper does not expose these operations.

### 4.10 Processing Jobs

| ID | Requirement | Priority |
|---|---|---|
| FR-JOB-001 | The system shall persist processing jobs. | High |
| FR-JOB-002 | The system shall support download, transcription, generation, and clip rerender job types. | High |
| FR-JOB-003 | The system shall maintain job status and progress. | High |
| FR-JOB-004 | The system shall record job errors. | High |
| FR-JOB-005 | The system shall process queued jobs sequentially. | High |
| FR-JOB-006 | A successful download shall trigger transcription scheduling. | High |
| FR-JOB-007 | The system shall recover queued jobs after application startup. | High |
| FR-JOB-008 | The system shall mark jobs interrupted if they were processing during an unexpected shutdown. | High |
| FR-JOB-009 | The system shall not automatically resume interrupted jobs. | High |
| FR-JOB-010 | The system shall support eligible job cancellation. | Medium |

### 4.11 Application Settings and Templates

| ID | Requirement | Priority |
|---|---|---|
| FR-APP-001 | The system shall store application settings by key. | Medium |
| FR-APP-002 | The system shall retrieve application settings. | Medium |
| FR-APP-003 | The system shall update and delete application settings. | Medium |
| FR-TPL-001 | The backend shall list rendering templates. | Medium |
| FR-TPL-002 | The backend shall retrieve template details. | Medium |
| FR-TPL-003 | The backend shall create custom templates. | Medium |
| FR-TPL-004 | The backend shall update and delete custom templates. | Medium |
| FR-TPL-005 | The backend shall prevent modification of built-in templates. | Medium |
| FR-TPL-006 | The backend shall support selecting a default template. | Medium |

The rendering-template API is registered in the backend but is not currently exposed by the main frontend API helper.

### 4.12 Storage and Backup

| ID | Requirement | Priority |
|---|---|---|
| FR-DAT-001 | The system shall store application data under `DaniClip-Data`. | High |
| FR-DAT-002 | The system shall store project media in project-specific directories. | High |
| FR-DAT-003 | The system shall create automatic SQLite backups. | High |
| FR-DAT-004 | The system shall retain the latest seven automatic backups. | High |
| FR-DAT-005 | The system shall verify backup integrity. | High |
| FR-DAT-006 | The system shall check foreign-key consistency during backup verification. | High |
| FR-DAT-007 | The system shall create a backup before migrating an existing database. | High |
| FR-DAT-008 | Normal application reinstall shall preserve the existing user data directory. | High |

---

## 5. External Interface Requirements

### 5.1 User Interface

The system shall provide a browser-based graphical interface.

Major interface areas include:

- Dashboard.
- New Project.
- Processing Workspace.
- My Projects.
- Project Details.
- Clip Library.
- Activity History.
- Storage Manager.
- Settings.
- Help & Support.
- Manual Video Editor prototype.

The interface should clearly communicate processing status, validation errors, and available actions.

### 5.2 Software Interfaces

| Interface | Purpose |
|---|---|
| React frontend | User interaction |
| FastAPI | Backend HTTP API |
| SQLite | Persistent records |
| FFmpeg | Audio and video processing |
| FFprobe | Media metadata inspection |
| Sherpa-ONNX | ASR inference |
| yt-dlp | URL metadata and downloading |
| Node.js | Runtime support for frontend and source downloading |

### 5.3 API Interface

The backend API shall use the `/api` prefix.

Main route groups:

| Route Group | Purpose |
|---|---|
| `/api/projects/` | Project operations |
| `/api/projects/{id}/settings/` | Generation settings |
| `/api/source-intake/` | URL metadata and source project creation |
| `/api/local-upload/` | Local video upload |
| `/api/processing-jobs/` | Job management |
| `/api/generated-clips/` | Generated clip management |
| `/api/captions/` | Transcript and caption-track operations |
| `/api/app-settings/` | Application settings |
| `/api/render-templates/` | Rendering template management |

Exact methods and request/response schemas shall be maintained in the API reference document.

### 5.4 File Interfaces

The system shall validate source files before processing.

Temporary files shall be stored in managed project directories and cleaned up when appropriate.

The application shall validate paths and avoid accessing files outside permitted project storage locations through media-serving operations.

---

## 6. Data Requirements

### 6.1 Database Entities

The current application model includes:

1. Project
2. ProjectGenerationSettings
3. ProcessingJob
4. GeneratedClip
5. AppSettings
6. OriginalTranscript
7. TranscriptWord
8. CaptionTrack

### 6.2 Data Relationships

- One project can have multiple processing jobs.
- One project can have multiple generated clips.
- A project can have one project generation settings record.
- A project can have multiple original transcript records.
- An original transcript can have multiple word records.
- A project can have multiple caption tracks.
- A caption track belongs to an original transcript.
- A generated clip can optionally reference a processing job.

### 6.3 Data Integrity

- Primary keys shall uniquely identify records.
- Foreign keys shall maintain relational consistency.
- Project deletion shall remove related records safely.
- Original transcript data shall remain separate from editable caption data.
- Timestamps and media paths shall be validated before important operations.

### 6.4 Storage Locations

The default application data root is:

`DaniClip-Data`

The SQLite database is:

`DaniClip-Data/daniclip.db`

Project media is stored under:

`DaniClip-Data/projects/{project_id}/`

Automatic backups are stored under:

`DaniClip-Data/backups/automatic/`

---

## 7. Non-Functional Requirements

### 7.1 Performance

The application should provide visible processing progress.

Media processing shall avoid loading entire large video files into application memory when streaming or chunked processing is practical.

No fixed processing-time guarantee is specified.

### 7.2 Reliability

- Processing failures shall be recorded.
- Incomplete media output shall be cleaned up where possible.
- Existing user data shall not be intentionally deleted during routine installation.
- Database migrations shall be preceded by a backup for existing databases.

### 7.3 Security and Privacy

- The backend shall bind to the loopback interface by default.
- The system shall validate user-supplied URLs.
- The system shall validate file paths before serving or modifying media.
- The system shall avoid logging sensitive media content unnecessarily.
- Project data shall remain local by default.
- The current release shall not require a hosted AI inference service.

### 7.4 Maintainability

The system shall keep UI, API, database models, and processing services logically separated.

### 7.5 Usability

The system shall display understandable status messages and processing errors.

### 7.6 Portability

The installer shall support different installation directories and drive letters.

### 7.7 Compatibility

The installer and application shall target supported 64-bit Windows environments.

---

## 8. System State and Error Handling

### 8.1 Processing Job States

The system may use the following job states:

- Queued.
- Processing.
- Cancelling.
- Completed.
- Failed.
- Cancelled.
- Interrupted.

### 8.2 Error Handling Requirements

The system shall:

1. Validate inputs before starting expensive operations.
2. Store useful processing error messages.
3. Mark failed jobs appropriately.
4. Clean up incomplete temporary output where possible.
5. Preserve completed outputs when a later independent stage fails.
6. Report startup and runtime failures through application logs or status responses.

### 8.3 Recovery Behaviour

On startup, jobs left in the processing state shall be marked interrupted.

The application shall preserve their recorded progress and completion metadata.

Automatic resume is not currently supported.

---

## 9. Verification and Acceptance Requirements

Each functional requirement shall be verified through an appropriate method:

- Inspection.
- Unit testing.
- Integration testing.
- API testing.
- Manual UI testing.
- End-to-end workflow testing.

Core acceptance scenarios:

| ID | Scenario | Expected Result |
|---|---|---|
| TC-001 | Upload supported local video | Project and source are created |
| TC-002 | Upload unsupported file | Validation error is returned |
| TC-003 | Submit supported URL | Metadata is retrieved |
| TC-004 | Create URL-based project | Download job is queued |
| TC-005 | Extract audio | Valid mono 16 kHz WAV is created |
| TC-006 | Run ASR | Timestamped transcript is saved |
| TC-007 | Run visual analysis | Structured scene data is created |
| TC-008 | Fuse transcript and visual data | Timeline analysis is created |
| TC-009 | Generate clips | Valid non-overlapping clips are rendered |
| TC-010 | Enable Pop captions | Pop captions appear in rendered output |
| TC-011 | Enable Box captions | Box captions appear in rendered output |
| TC-012 | Interrupt application during a job | Processing job is marked interrupted on restart |
| TC-013 | Create automatic backup | Backup passes integrity verification |
| TC-014 | Delete project with active job | Deletion is rejected |
| TC-015 | Reinstall application | Existing user data is preserved |

These are required verification scenarios; they do not imply that a formal automated test suite already exists.

---

## 10. Requirements Traceability

Every requirement ID in this SRS should be linked to:

- Its originating product requirement.
- Its implementation component.
- Its verification test.
- Its current implementation status.

The separate `REQUIREMENTS_TRACEABILITY_MATRIX.md` will maintain these mappings.

---

## 11. Known Implementation Limitations

The following limitations must be considered during development and testing:

1. Manual Video Editor is currently a UI prototype.
2. Project editing and generation settings routes are placeholders.
3. Visual analysis detects scenes and samples frames but does not semantically understand them.
4. Highlight detection uses heuristics and does not guarantee viral performance.
5. Blur Background is the active generation layout.
6. Some rendering template and caption-track backend operations are not integrated into the main frontend API helper.
7. Interrupted jobs require manual retry.
8. The current user-facing caption language selection is English.
9. Automated regression test coverage remains incomplete.
10. Export quality configuration does not currently guarantee a specific output resolution.

---

## 12. Future Requirements

Potential future requirements include:

- Functional timeline-based video editing.
- Additional active video layouts.
- Expanded language support.
- More advanced transcript editing.
- Improved highlight detection.
- Stronger automated testing.
- Better performance diagnostics.
- Expanded rendering template integration.
- Optional cloud capabilities after the local-first roadmap.

Future requirements must not be treated as completed functionality until implemented and verified.

---

## 13. Document Approval and Change Control

This SRS is the technical requirements baseline for DaniClip Studio.

Any significant change shall be reviewed for its effect on:

- Product scope.
- Architecture.
- Database structure.
- API contracts.
- Data integrity.
- Privacy.
- Testing.
- Installation.
- Existing user workflows.

Changes should be reflected in this document and the related requirements traceability matrix.

---

**End of Software Requirements Specification**

*DaniClip Studio — Local-first video clipping workspace.*