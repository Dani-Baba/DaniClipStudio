# Operations and Maintenance Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Operations and Maintenance |
| Version | 1.0 |
| Status | Development |
| Project | DaniClip Studio |
| Application Type | Local-first Video Clipping Workspace |
| Platform | Windows 10/11 |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document defines the operational procedures and maintenance activities required to keep DaniClip Studio reliable and usable.

It covers:

- Application startup and shutdown.
- Runtime management.
- Database maintenance.
- Backup and recovery.
- Processing queue operations.
- Media storage management.
- Troubleshooting.
- Dependency maintenance.
- Performance monitoring.
- Future maintenance improvements.

### 1.2 Scope

This document applies to the local application environment, including its frontend, backend, database, runtime dependencies, media processing components and persistent user data.

---

## 2. Application Overview

DaniClip Studio is a local-first video clipping application.

Its main components include:

| Component | Technology |
|---|---|
| Frontend | React |
| Frontend Build | Vite |
| Backend | FastAPI |
| Database | SQLite |
| ORM | SQLModel |
| Speech Recognition | Sherpa-ONNX |
| ASR Model | Parakeet TDT 0.6B INT8 |
| Media Processing | FFmpeg |
| Runtime | Python and Node.js |

The application runs locally and communicates through its localhost API.

---

## 3. Daily Operations

### 3.1 Starting the Application

The normal startup procedure is:

1. Locate the DaniClip Studio installation directory.
2. Run `scripts\start.bat`.
3. Wait for backend startup.
4. Allow the browser to open.
5. Confirm that the application interface loads.
6. Check that project data is accessible.

### 3.2 Stopping the Application

1. Finish or stop active work safely.
2. Close the application browser tab.
3. Stop the backend using the startup terminal's normal shutdown method.
4. Confirm that the process has stopped.

Avoid force-closing the application during database migrations or important file operations.

### 3.3 Normal Operation Checks

During normal use, verify:

- Projects open correctly.
- Source videos are accessible.
- Processing jobs report meaningful status.
- Generated clips are saved.
- Captions and transcripts are available.
- Database operations complete successfully.

---

## 4. Backend Operations

### 4.1 Backend Responsibilities

The backend manages:

- Project records.
- Project settings.
- Source intake.
- Local uploads.
- Processing jobs.
- Transcription.
- Clip generation.
- Caption operations.
- Rendering.
- Database access.

### 4.2 Backend Health

The application provides health-related endpoints:

- `/health`
- `/api/health`
- `/api/`
- `/database-check`
- `/api/database-check`

These endpoints help verify application and database availability.

### 4.3 Backend Failure Handling

If the backend fails:

1. Review the terminal output.
2. Identify the first relevant error.
3. Check Python runtime availability.
4. Check backend dependencies.
5. Check database accessibility.
6. Check whether port 8000 is already in use.
7. Restart only after identifying the likely cause.

---

## 5. Frontend Operations

### 5.1 Frontend Responsibilities

The React frontend provides:

- Project creation.
- Project management.
- Source selection.
- Processing workspace.
- Clip review.
- Caption controls.
- Rendering interactions.
- Application settings.

### 5.2 Frontend Build

The production frontend is generated in:

`frontend\dist`

The backend serves the production frontend from this directory.

A missing or incomplete build may prevent the application interface from loading.

### 5.3 Frontend Maintenance

When frontend code changes:

1. Review the modified files.
2. Run the configured frontend build.
3. Check build output.
4. Verify the application interface.
5. Test important user workflows.

---

## 6. Database Operations

### 6.1 Database Location

`DaniClip-Data\daniclip.db`

Database engine:

SQLite.

### 6.2 Database Responsibilities

The database stores structured application information, including:

- Projects.
- Project settings.
- Processing jobs.
- Generated clip records.
- Transcript records.
- Caption-related information.
- Application settings.

### 6.3 Startup Initialization

The database startup sequence includes:

1. Model registration.
2. Table creation.
3. Migration execution.
4. Recent automatic backup.
5. Interrupted job recovery.
6. Processing queue initialization.
7. Automatic backup scheduler startup.

### 6.4 Database Integrity

Database integrity should be checked when:

- An unexpected shutdown occurs.
- Database errors appear.
- A migration fails.
- Project records appear inconsistent.
- A backup restoration is performed.

### 6.5 Database Maintenance Rules

- Do not manually edit the database during normal application operation.
- Do not delete database files while the backend is running.
- Create a backup before manual database changes.
- Verify database integrity after recovery.
- Preserve the original database until restoration is confirmed.

---

## 7. Backup and Recovery Operations

### 7.1 Automatic Backup Configuration

Automatic backups are configured as follows:

| Setting | Configuration |
|---|---|
| Backup Interval | 24 hours |
| Retention | 7 backups |
| Backup Directory | `DaniClip-Data\backups\automatic` |
| Database | SQLite |

### 7.2 Backup Scope

Automatic database backups protect the database records.

They should not be assumed to include every original video, generated clip, temporary media file or external runtime component.

### 7.3 Recommended Manual Backup

Before major changes:

1. Stop DaniClip Studio.
2. Copy the `DaniClip-Data` directory.
3. Store the copy in a separate safe location.
4. Confirm that important files are present.
5. Keep the backup until the operation is verified.

### 7.4 Recovery Procedure

If the database becomes corrupted:

1. Stop the application.
2. Identify the latest known-good database backup.
3. Preserve a copy of the current database.
4. Verify the selected backup.
5. Restore it using a controlled procedure.
6. Start the application.
7. Verify database integrity.
8. Confirm that projects are accessible.

Do not overwrite the only available database copy during recovery.

---

## 8. Processing Queue Operations

### 8.1 Queue Architecture

The current processing queue uses:

- `asyncio.Queue`.
- One processing worker.
- `asyncio.to_thread` for blocking work.

The single-worker design limits concurrent processing demand.

### 8.2 Queue Startup

At startup, queued jobs are loaded from the database and prepared for processing.

### 8.3 Interrupted Jobs

Jobs that were processing when the application stopped are identified during startup recovery.

They are marked as interrupted while preserving existing progress information.

Automatic continuation of interrupted jobs is not currently guaranteed.

### 8.4 Queue Maintenance

Monitor:

- Queued jobs.
- Processing jobs.
- Completed jobs.
- Failed jobs.
- Interrupted jobs.
- Processing error messages.

Do not manually modify job records while processing is active.

---

## 9. AI and Media Runtime Maintenance

### 9.1 Speech Recognition

The application uses:

**Parakeet TDT 0.6B INT8**

Runtime:

**Sherpa-ONNX**

Configured processing characteristics:

- Language: English.
- Audio sample rate: 16 kHz.
- Configured threads: 2.

### 9.2 Model Files

The required model files must remain available in the configured model directory.

Missing or invalid model files may prevent transcription.

### 9.3 FFmpeg Maintenance

FFmpeg and ffprobe are required for media operations.

Maintenance checks should verify:

- FFmpeg executable availability.
- ffprobe executable availability.
- Runtime path configuration.
- Compatibility with supported media.
- Rendering output.

### 9.4 Media Processing

Monitor:

- CPU usage.
- Available RAM.
- Disk space.
- Temporary files.
- Rendering duration.
- Failed processing jobs.

Large video files may require significant storage and processing time.

---

## 10. Storage Maintenance

### 10.1 Storage Responsibilities

The persistent data directory contains application-managed project data.

Media storage may include:

- Original source videos.
- Downloaded source media.
- Uploaded media.
- Generated clips.
- Thumbnails.
- Transcription-related data.
- Database backups.

### 10.2 Disk Space Management

Users should maintain sufficient free disk space.

Before large processing operations, consider:

- Source file size.
- Expected generated output.
- Temporary processing files.
- Available backup space.

### 10.3 File Cleanup

Only files confirmed to be unnecessary should be removed.

Do not manually delete project media or database records without understanding their relationships.

### 10.4 Reinstallation

The `DaniClip-Data` directory should be preserved during application reinstallation.

A separate backup is recommended before reinstalling.

---

## 11. Dependency Maintenance

### 11.1 Backend Dependencies

Backend dependencies are defined by the project's dependency configuration.

Maintenance should include:

- Reviewing dependency versions.
- Checking compatibility.
- Installing required packages.
- Reviewing security advisories.
- Testing backend startup after changes.

### 11.2 Frontend Dependencies

Frontend dependencies are managed through npm and the package lock file.

Changes should be followed by:

1. Dependency installation.
2. Production build.
3. Frontend verification.
4. API integration testing.

### 11.3 Runtime Updates

Python, Node.js, FFmpeg and Sherpa-ONNX updates should be reviewed before adoption.

Avoid updating runtime components without compatibility testing.

---

## 12. Monitoring and Diagnostics

### 12.1 Important Operational Indicators

| Indicator | Purpose |
|---|---|
| Backend availability | Confirms API startup |
| Database integrity | Detects database problems |
| Disk space | Prevents storage exhaustion |
| RAM usage | Helps diagnose resource pressure |
| CPU usage | Helps identify processing bottlenecks |
| Job status | Tracks processing operations |
| Model availability | Confirms transcription readiness |
| FFmpeg availability | Confirms media processing readiness |

### 12.2 Diagnostic Information

When reporting a problem, record:

- What operation failed.
- The relevant project or job.
- The error message.
- Whether the problem is reproducible.
- Whether it occurred after an update.
- Whether the database and media files remain accessible.

Avoid including private credentials or sensitive personal information in shared diagnostic reports.

---

## 13. Troubleshooting Procedures

### 13.1 Application Does Not Start

Check:

- Startup script location.
- Python runtime.
- Backend dependencies.
- Port availability.
- Database access.

### 13.2 Database Errors

Check:

- Database file availability.
- File permissions.
- SQLite integrity.
- Recent backup availability.
- Recent migration changes.

### 13.3 Transcription Errors

Check:

- Model file availability.
- Sherpa-ONNX dependencies.
- Audio input validity.
- Available RAM.
- Backend error output.

### 13.4 Rendering Errors

Check:

- FFmpeg availability.
- Source media validity.
- Rendering configuration.
- Output directory permissions.
- Available disk space.

### 13.5 Frontend Errors

Check:

- Browser console.
- Backend health.
- API responses.
- Frontend build output.
- Vite configuration.

---

## 14. Maintenance Schedule

| Frequency | Maintenance Activity |
|---|---|
| Daily | Review application errors and important job failures |
| Daily | Confirm important project data is accessible |
| Every 24 hours | Automatic database backup |
| Weekly | Review disk space and backup availability |
| Weekly | Check dependency and runtime health |
| Monthly | Review application stability and performance |
| Before updates | Create a separate backup |
| After updates | Verify startup, database and main workflows |
| Periodically | Test backup restoration |

This schedule is a recommended operational guideline.

---

## 15. Maintenance Change Management

Before changing application components:

1. Identify the reason for the change.
2. Review affected components.
3. Preserve important project data.
4. Create a backup where appropriate.
5. Apply the change.
6. Run relevant tests.
7. Verify application startup.
8. Record the result.
9. Roll back if critical functionality is broken.

Database schema changes must use controlled migrations.

---

## 16. Operational Risks

| Risk | Impact | Recommended Response |
|---|---|---|
| Unexpected shutdown | Interrupted jobs | Startup recovery and database backup |
| Database corruption | Project data issues | Restore verified backup |
| Disk exhaustion | Upload or rendering failure | Monitor available storage |
| Missing model files | Transcription failure | Verify or reinstall model |
| FFmpeg failure | Media processing failure | Check runtime and executable |
| Dependency incompatibility | Startup or build failure | Restore compatible versions |
| Interrupted download | Incomplete source media | Retry and validate download |
| Accidental deletion | Data loss | Restore independent backup |

---

## 17. Future Maintenance Improvements

Potential improvements include:

- Automated health monitoring.
- More detailed processing diagnostics.
- Backup restoration automation.
- Complete project backup and restore.
- Improved interrupted-job recovery.
- Better storage cleanup management.
- Dependency vulnerability monitoring.
- Automated maintenance reports.
- More comprehensive application logging.
- Performance profiling for low-resource computers.

---

## 18. Operational Acceptance Criteria

DaniClip Studio operations are considered healthy when:

- The application starts successfully.
- The backend is accessible locally.
- The frontend loads correctly.
- The database is accessible.
- Projects can be opened and managed.
- Source media can be processed.
- Transcription can access its required model.
- FFmpeg is available for media operations.
- Generated outputs are stored correctly.
- Automatic backup operations are functioning.
- Existing user data remains preserved.

---

**End of Operations and Maintenance Document**

*DaniClip Studio — Local-first video clipping workspace.*