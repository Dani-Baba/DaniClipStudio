# Product Requirements Document (PRD)

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Product Requirements Document |
| Product | DaniClip Studio |
| Version | 1.0 |
| Status | Development |
| Platform | Windows 10 / Windows 11 (64-bit) |
| Architecture | Local-first, single-user application |
| Prepared By | M.Danish |
| Last Updated | 29 December 2026 |

---

## 1. Product Overview

DaniClip Studio is a local-first video clipping and automation application designed to transform long-form video content into shorter, potentially engaging clips.

The product combines local speech recognition, transcript analysis, visual scene detection, highlight candidate selection, caption rendering, and automated video generation.

The application provides a browser-based user interface while its backend, database, AI model, and media processing pipeline run locally on the user's computer.

## 2. Problem Statement

Creating short-form video clips from long videos requires significant manual effort.

Common challenges include:

- Watching lengthy videos to identify useful moments.
- Finding accurate dialogue timestamps.
- Selecting suitable clip boundaries.
- Creating captions and synchronizing them with speech.
- Rendering videos in different aspect ratios.
- Organizing original videos and generated clips.
- Managing processing failures and project data.

DaniClip Studio aims to reduce this workload through an integrated local video processing workflow.

## 3. Product Vision

To provide an accessible, locally operated video clipping workspace that combines AI-assisted content analysis and automated media production without requiring users to depend on a hosted AI processing service.

The long-term vision is to support a more complete workflow from source video intake to editable, export-ready short-form content.

## 4. Product Goals

### 4.1 Primary Goals

1. Provide local video upload and supported URL intake.
2. Generate timestamped speech transcripts using a local AI model.
3. Analyze video scenes and transcript information.
4. Identify potential highlight moments.
5. Automatically generate short video clips.
6. Render synchronized captions.
7. Manage projects, jobs, and generated media.
8. Maintain local application data and database backups.
9. Simplify installation and application startup.

### 4.2 Secondary Goals

- Improve processing reliability.
- Provide useful processing progress information.
- Support configurable caption appearance.
- Provide reusable rendering configurations.
- Improve storage management.
- Establish a maintainable software architecture.

## 5. Target Users

### Primary Users

Content creators who produce short-form video content from longer recordings.

### Secondary Users

- Video editors.
- Social media content teams.
- Streamers and gaming creators.
- Podcast and interview editors.
- Users who prefer local media processing.

### User Characteristics

The application should be approachable for users who have limited technical knowledge.

Installation, project creation, processing status, clip preview, and storage management should be accessible through the graphical interface.

## 6. Product Scope

### 6.1 Current Product Scope

The current implementation includes:

| Feature | Status |
|---|---|
| Local video upload | Implemented |
| Supported URL metadata intake | Implemented |
| Online video downloading | Implemented |
| Project creation and management | Implemented |
| Local speech recognition | Implemented |
| Word-level transcript storage | Implemented |
| Audio chunking | Implemented |
| Visual scene detection | Implemented |
| Transcript-visual fusion | Implemented |
| Heuristic highlight detection | Implemented |
| Automatic clip selection | Implemented |
| FFmpeg clip rendering | Implemented |
| Pop caption animation | Implemented |
| Box caption animation | Implemented |
| Processing job queue | Implemented |
| Processing progress tracking | Implemented |
| Local SQLite database | Implemented |
| Automatic database backups | Implemented |
| Interrupted-job recovery | Implemented |
| Local storage management interface | Implemented |
| Manual video editor | UI prototype |
| Project editing route | Placeholder |
| Generation settings route | Placeholder |

### 6.2 Out of Scope for Current Release

The following are not considered completed product capabilities:

- Fully functional timeline-based manual video editing.
- Semantic AI understanding of video frames.
- Guaranteed viral-content prediction.
- Fully implemented advanced rendering layouts.
- Cloud AI processing.
- Multi-user accounts and authentication.
- Cloud project synchronization.
- Collaborative editing.

These may be considered in future development.

## 7. Functional Requirements

### FR-01: Source Video Intake

The system shall allow users to provide a video through local upload or a supported video URL.

### FR-02: Local Video Upload

The system shall accept supported video formats and validate uploaded files.

Current maximum upload size: 5 GB.

### FR-03: URL Metadata Retrieval

The system shall retrieve available metadata from supported video URLs before source acquisition.

### FR-04: Source Download

The system shall download supported online video sources using the configured download quality.

Supported quality selections:

- 480p
- 720p
- 1080p

### FR-05: Project Management

The system shall allow users to create, view, update, and delete projects.

Project deletion shall be rejected while active processing jobs exist.

### FR-06: Project Generation Settings

The system shall support configurable generation properties:

- Clip duration.
- Number of clips.
- Video aspect ratio.
- Caption language.
- Caption enablement.
- Caption animation style.
- Layout configuration.
- Export quality setting.
- Title generation.
- Description generation.
- Tag generation.

### FR-07: Audio Extraction

The system shall extract audio from source videos using FFmpeg.

The extracted audio shall be converted to mono, 16 kHz WAV for speech recognition.

### FR-08: Audio Chunking

The system shall divide audio into manageable chunks using silence-aware boundary selection.

### FR-09: Speech Recognition

The system shall use the locally installed Parakeet TDT 0.6B INT8 model through Sherpa-ONNX.

### FR-10: Transcript Storage

The system shall store the original transcript and timestamped word-level records separately from editable caption data.

### FR-11: Visual Analysis

The system shall analyze video metadata, detect scene changes, and extract sampled frames.

### FR-12: Transcript-Visual Fusion

The system shall combine transcript timing and visual scene information into a structured analysis timeline.

### FR-13: Highlight Detection

The system shall identify and rank candidate highlight moments using available dialogue and visual evidence.

The system shall not represent heuristic scores as guaranteed virality predictions.

### FR-14: Automatic Clip Generation

The system shall select suitable non-overlapping highlight candidates according to the configured clip count and duration.

### FR-15: Caption Rendering

The system shall support word-timed Pop and Box caption rendering.

### FR-16: Video Rendering

The system shall render selected clips using FFmpeg.

The currently active generation layout is Blur Background.

### FR-17: Generated Clip Management

The system shall store generated clips and associated metadata and support viewing, updating, rerendering, and deletion through available application operations.

### FR-18: Processing Job Management

The system shall maintain processing job status and progress.

Supported job types include:

- Source download.
- Transcription and analysis.
- Clip generation.
- Individual clip rerendering.

### FR-19: Processing Recovery

The system shall identify jobs left in the processing state after an unexpected shutdown and mark them as interrupted.

Users may manually retry eligible work.

### FR-20: Application Settings

The system shall provide backend storage and retrieval for application settings.

### FR-21: Rendering Templates

The backend shall provide built-in and custom rendering template management operations.

### FR-22: Local Data Storage

The system shall store project information and generated media locally.

### FR-23: Database Backup

The system shall create automatic SQLite backups and verify backup integrity.

The automatic backup policy currently retains the latest seven backups.

### FR-24: Application Installation

The installer shall configure required runtimes, dependencies, frontend build, and the local speech recognition model.

### FR-25: Application Launch

The launcher shall start the local backend, verify readiness, and open the browser interface.

## 8. Non-Functional Requirements

### NFR-01: Local Operation

The application shall run its backend on the local machine.

### NFR-02: Privacy

Project database records, source media, and generated media shall be stored locally by default.

### NFR-03: Reliability

Processing failures should be recorded and reflected in job status.

### NFR-04: Data Integrity

Database backup operations shall verify SQLite integrity and foreign-key consistency.

### NFR-05: Maintainability

Frontend, backend, database models, and processing services shall remain logically separated.

### NFR-06: Usability

The interface shall provide clear project status and processing feedback.

### NFR-07: Installation

Installation shall not require Windows Package Manager.

### NFR-08: Portability

The installer shall support installation in different project directories and drive locations.

### NFR-09: Storage Preservation

Reinstallation should preserve the existing `DaniClip-Data` directory.

### NFR-10: Processing Validation

Media inputs, processing parameters, and important file paths shall be validated before use.

### NFR-11: Single-User Operation

The current product is designed for a single local user and does not implement multi-user authentication.

### NFR-12: Performance

Processing performance shall depend on available CPU, memory, disk performance, source video properties, and model execution requirements.

No fixed processing-time guarantee is defined.

## 9. User Experience Requirements

The application should provide:

- A dashboard for accessing major workflows.
- A dedicated new-project workflow.
- A processing workspace with progress information.
- Project details and generated clip previews.
- A clip library.
- Activity history.
- Storage management.
- Application settings.
- Help and support information.

The interface direction is a compact dark purple and black visual style.

The manual editor remains a prototype until actual editing operations are connected to the backend.

## 10. Data Requirements

The application currently uses SQLite with SQLModel.

Major data entities include:

1. Project.
2. ProjectGenerationSettings.
3. ProcessingJob.
4. GeneratedClip.
5. AppSettings.
6. OriginalTranscript.
7. TranscriptWord.
8. CaptionTrack.

Project media is stored in separate project-specific directories.

Original transcript data is maintained separately from editable caption tracks.

## 11. External Dependencies

| Dependency | Purpose |
|---|---|
| Python | Backend execution |
| Node.js and npm | Frontend dependency management and build |
| FFmpeg | Audio/video processing |
| FFprobe | Media inspection |
| Sherpa-ONNX | Speech recognition runtime |
| Parakeet TDT | Speech recognition model |
| yt-dlp | Online source metadata and downloading |
| aria2 | Parallel installer downloads |

Third-party software is subject to its respective license and terms.

## 12. Constraints and Assumptions

### Constraints

- Current target platform is 64-bit Windows.
- Application is designed for one local user.
- Speech recognition uses a locally installed model.
- Initial installation requires internet access.
- Online source availability depends on third-party platforms.
- Video processing can require substantial disk space and processing time.
- Current visual analysis does not perform semantic scene understanding.

### Assumptions

- The user has permission to process supplied video content.
- Required model and runtime downloads remain accessible.
- Sufficient local disk space is available.
- Supported media files can be decoded by the installed FFmpeg build.

## 13. Risks

| Risk | Potential Impact | Mitigation |
|---|---|---|
| Large model download | Slow installation | Parallel downloads and caching |
| Insufficient disk space | Failed processing | Storage validation and user guidance |
| Unsupported video codec | Media processing failure | FFmpeg validation and clear errors |
| ASR inaccuracies | Incorrect captions and timing | Transcript review and uncertainty handling |
| Heuristic highlight scoring | Weak clip selection | Human review and future algorithm improvements |
| Unexpected shutdown | Interrupted jobs | Startup recovery and manual retry |
| Database corruption | Project data loss | Automatic backups and integrity checks |
| Third-party platform changes | URL download failures | Dependency updates and source validation |

## 14. Product Roadmap

The following represents planned development direction, not a guarantee that every item is already implemented.

### Phase 1 — Caption Styles and Video Layouts

- Improve Pop and Box caption styles.
- Refine caption configuration.
- Implement additional rendering layouts.
- Improve render consistency.

### Phase 2 — Manual Video Editor

- Connect actual media to the timeline.
- Implement editing operations.
- Implement clip trimming and splitting.
- Add functional text and audio editing.
- Implement export operations.
- Add undo and redo support.

### Phase 3 — Project Management and Storage

- Improve project organization.
- Improve storage visibility.
- Improve project-level controls.
- Refine cleanup and retention workflows.

### Phase 4 — Settings, Usability, and Performance

- Improve configuration experience.
- Improve error handling.
- Optimize processing performance.
- Improve application usability.

### Phase 5 — Installer and Distribution

- Improve fresh-machine installation.
- Validate update and reinstall behaviour.
- Preserve user data across updates.
- Improve installation diagnostics.

### Future Considerations

- Advanced AI-assisted visual understanding.
- More flexible caption and rendering presets.
- Additional language support.
- Optional cloud capabilities after the local-first foundation is mature.

## 15. Acceptance Criteria

The product's current core workflow should satisfy these criteria:

1. A user can create a project using a supported local video.
2. A user can create a project using a supported video URL.
3. The backend can extract and process source audio.
4. The local ASR model can generate timestamped transcript data.
5. Visual analysis and transcript fusion can produce structured analysis.
6. The highlight detection service can generate ranked candidates.
7. The generation pipeline can render selected clips.
8. Supported caption styles can be rendered.
9. Generated clips can be accessed through project workflows.
10. Processing status and errors are persisted.
11. Database backups can be verified.
12. Interrupted processing jobs can be identified during startup.
13. The installer can prepare the application on a fresh supported Windows installation.

Formal acceptance testing and automated regression coverage remain development work.

## 16. Success Metrics

Future product evaluation should consider:

- Successful installation rate.
- Successful project creation rate.
- Processing completion rate.
- Speech transcription accuracy.
- Clip boundary quality.
- Caption synchronization accuracy.
- Rendering failure rate.
- Recovery success rate.
- User satisfaction.
- Average processing time relative to source duration.

Numeric performance targets should be established after collecting representative test data.

## 17. Approval and Change Management

This PRD serves as the product scope and requirements baseline for DaniClip Studio.

Changes to requirements should be reviewed against:

- Current implementation.
- User experience.
- Technical feasibility.
- Data integrity.
- Performance.
- Privacy.
- Development priorities.

Major scope changes should be recorded in project change-management documentation.

---

**End of Product Requirements Document**

*DaniClip Studio — Local-first video clipping workspace.*