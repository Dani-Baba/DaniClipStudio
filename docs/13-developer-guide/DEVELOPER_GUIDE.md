# Developer Guide

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Developer Guide |
| Version | 1.0 |
| Status | Development |
| Project | DaniClip Studio |
| Backend | Python / FastAPI |
| Frontend | React / Vite |
| Database | SQLite |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document provides technical guidance for developers working on DaniClip Studio.

It explains the project structure, development environment, application architecture, backend, frontend, database, processing services, runtime dependencies and development workflow.

### 1.2 Project Overview

DaniClip Studio is a local-first video clipping workspace.

Its main purpose is to help users convert longer videos into shorter clips using:

- Video source intake.
- Local video uploads.
- Speech recognition.
- Transcript processing.
- Highlight detection.
- Clip generation.
- Caption configuration.
- FFmpeg rendering.
- Local project storage.

### 1.3 Development Principles

Development should follow these principles:

1. Local-first architecture.
2. Clear separation of frontend and backend responsibilities.
3. Reusable service modules.
4. Controlled database changes.
5. Persistent user data.
6. Reliable media processing.
7. Maintainable code structure.
8. Beginner-friendly setup and troubleshooting.
9. No unnecessary cloud dependency in the current processing workflow.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React |
| Frontend Build Tool | Vite |
| Backend | Python |
| API Framework | FastAPI |
| Data Models | SQLModel |
| Database | SQLite |
| Speech Recognition | Sherpa-ONNX |
| ASR Model | Parakeet TDT 0.6B INT8 |
| Media Processing | FFmpeg |
| Source Downloading | yt-dlp |
| Package Management | pip and npm |
| Version Control | Git |

### 2.1 Backend

The backend handles application logic, API endpoints, database operations and media processing workflows.

### 2.2 Frontend

The frontend provides the user interface and communicates with the backend through HTTP API requests.

### 2.3 Database

SQLite stores structured application information and project-related records.

### 2.4 AI and Media Processing

Sherpa-ONNX runs the configured Parakeet speech recognition model.

FFmpeg handles media processing and rendering.

---

## 3. Development Environment

### 3.1 Operating System

The primary development environment is Windows 10/11 64-bit.

### 3.2 Required Tools

Development requires:

- Python 3.11.
- Node.js and npm.
- Git.
- FFmpeg.
- A code editor.
- Internet access for dependency installation.

### 3.3 Repository Location

Example:

`D:\DaniClipStudio`

### 3.4 Backend Virtual Environment

The backend uses a Python virtual environment:

`backend\.venv`

Activate it from CMD:

```cmd
cd /d D:\DaniClipStudio\backend
.venv\Scripts\activate
```

### 3.5 Frontend Environment

The frontend dependencies are managed inside:

`frontend\node_modules`

The package lock file should be used to maintain dependency consistency.

---

## 4. Project Directory Structure

The main project structure is organized as follows:

```text
DaniClipStudio/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── routers/
│   │   └── services/
│   └── .venv/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   ├── package-lock.json
│   └── dist/
│
├── DaniClip-Data/
│   ├── daniclip.db
│   ├── backups/
│   ├── models/
│   └── projects/
│
├── Runtime/
│
├── scripts/
│
├── docs/
│
├── tests/
│
├── setup.bat
└── README.txt
```

The structure above is a logical overview. Additional files and directories may exist in the actual repository.

---

## 5. Backend Architecture

### 5.1 Backend Entry Point

Main application entry point:

`backend\app\main.py`

This module initializes the FastAPI application and registers the application's routers.

### 5.2 API Routers

The backend registers the following router groups:

| Router | Responsibility |
|---|---|
| Projects | Project management |
| Project Settings | Project configuration |
| Processing Jobs | Processing job management |
| Generated Clips | Generated clip records |
| App Settings | Application settings |
| Source Intake | External source handling |
| Captions | Caption operations |
| Local Upload | Local video uploads |
| Render Templates | Rendering templates |

The API routes use the `/api` prefix.

### 5.3 Backend Services

Service modules contain reusable application logic.

Major service responsibilities include:

- Storage management.
- Source metadata retrieval.
- Video downloading.
- Speech recognition.
- Transcript processing.
- Transcript and visual signal fusion.
- Highlight selection.
- Processing queue management.
- Clip generation.
- Caption rendering.
- Recovery operations.
- Runtime executable resolution.

### 5.4 Development Rule

Avoid placing large processing workflows directly inside API route handlers.

Keep business logic in the appropriate service modules wherever practical.

---

## 6. Frontend Architecture

### 6.1 Frontend Responsibilities

The frontend manages:

- Navigation.
- Project creation.
- Source selection.
- Processing workspace.
- Clip review.
- Caption configuration.
- Rendering interactions.
- Application settings.

### 6.2 API Communication

The frontend communicates with the backend using the `/api` route.

During Vite development, the proxy forwards requests to:

`http://127.0.0.1:8000`

### 6.3 Production Build

The production frontend is generated in:

`frontend\dist`

The backend serves this directory for the production application.

### 6.4 Frontend Development Rules

- Keep components focused on clear responsibilities.
- Reuse common UI components.
- Handle API errors explicitly.
- Display meaningful processing status.
- Avoid fake progress indicators.
- Keep UI state consistent with backend data.
- Preserve the established visual design system.

---

## 7. Database Development

### 7.1 Database Technology

DaniClip Studio uses SQLite through SQLModel.

Database path:

`DaniClip-Data\daniclip.db`

### 7.2 Models

The backend model layer includes entities for:

- Projects.
- Project settings.
- Processing jobs.
- Generated clips.
- Original transcripts.
- Transcript words.
- Captions.
- Application settings.

The exact model fields and relationships are documented in:

`docs\06-database\DATABASE_DESIGN.md`

### 7.3 Database Initialization

The application startup sequence includes:

1. Model registration.
2. Table creation.
3. Database migrations.
4. Recent automatic backup.
5. Interrupted job recovery.
6. Processing queue initialization.
7. Automatic backup scheduler startup.

### 7.4 Database Change Rules

Before changing database models:

1. Identify affected models.
2. Review existing relationships.
3. Check existing records.
4. Create a migration where required.
5. Protect existing data.
6. Test the migration.
7. Verify database integrity.

Do not casually delete or recreate the production database.

---

## 8. Processing Pipeline

### 8.1 Processing Overview

The processing workflow includes:

1. Source validation.
2. Video upload or download.
3. Media metadata extraction.
4. Audio preparation.
5. Speech recognition.
6. Transcript processing.
7. Visual signal analysis.
8. Highlight selection.
9. Clip generation.
10. Caption processing.
11. Final rendering.

### 8.2 Speech Recognition

The current speech recognition configuration uses:

- Parakeet TDT 0.6B INT8.
- Sherpa-ONNX.
- English language.
- 16 kHz audio.
- Two configured processing threads.

### 8.3 Visual Analysis

Visual analysis uses FFmpeg-based media processing.

The configured analysis includes scene detection and periodic frame sampling.

This should not be described as a complete semantic AI video understanding system.

### 8.4 Highlight Detection

Highlight selection uses transcript evidence and available visual signals.

It is a heuristic workflow and does not guarantee viral performance.

### 8.5 Rendering

FFmpeg is used to generate the final video output.

Caption and layout configurations are applied through the rendering workflow.

---

## 9. Processing Queue and Recovery

### 9.1 Queue Architecture

The current processing queue uses:

- `asyncio.Queue`.
- One processing worker.
- `asyncio.to_thread` for blocking operations.

### 9.2 Job Persistence

Processing jobs are stored in the database.

Queued jobs are recovered from the database during application startup.

### 9.3 Interrupted Job Recovery

Jobs that were processing during an unexpected shutdown are marked as interrupted.

Existing progress information is preserved.

Automatic continuation of interrupted jobs is not currently guaranteed.

### 9.4 Development Considerations

When changing queue behaviour, verify:

- Job status transitions.
- Database consistency.
- Duplicate processing prevention.
- Shutdown behaviour.
- Error handling.
- Recovery behaviour.

---

## 10. Storage and File Management

### 10.1 Persistent Storage

The persistent application data directory is:

`DaniClip-Data`

### 10.2 Storage Responsibilities

The storage layer manages:

- Project directories.
- Original media.
- Generated clips.
- Thumbnails.
- Transcription-related files.
- Other project-specific assets.

### 10.3 Storage Development Rules

- Keep project files associated with their project.
- Validate filesystem paths.
- Avoid unsafe path construction.
- Preserve existing project data.
- Handle missing files safely.
- Avoid deleting files without verifying their ownership and usage.

### 10.4 Reinstallation Compatibility

Application updates and reinstallations must preserve the existing `DaniClip-Data` directory.

---

## 11. API Development

### 11.1 API Framework

FastAPI provides the backend HTTP interface.

### 11.2 API Documentation

The API reference is maintained in:

`docs\07-api\API_REFERENCE.md`

### 11.3 API Development Rules

When adding or modifying an endpoint:

1. Identify the responsible router.
2. Define request validation.
3. Define response behaviour.
4. Handle errors.
5. Check database interactions.
6. Update API documentation.
7. Test frontend integration.

### 11.4 Local API

The backend is configured for local access at:

`127.0.0.1:8000`

Do not change this to unrestricted network binding without a separate security review.

---

## 12. Runtime Management

### 12.1 Runtime Components

The application-managed runtime may include:

- Portable Python.
- Portable Node.js.
- FFmpeg.
- Sherpa-ONNX dependencies.
- ASR model files.

### 12.2 Runtime Resolution

Application services should resolve runtime executables through the configured runtime management layer.

Avoid hardcoding machine-specific executable paths in business logic.

### 12.3 Runtime Updates

Before updating runtime components:

1. Review compatibility.
2. Verify package integrity.
3. Test the backend.
4. Test the frontend build.
5. Test transcription.
6. Test rendering.

---

## 13. Installation and Deployment

### 13.1 Installer

The main installation entry point is:

`setup.bat`

### 13.2 Installer Responsibilities

The installer prepares:

- Portable runtimes.
- Backend dependencies.
- Frontend dependencies.
- FFmpeg.
- ASR model files.
- Frontend production build.

### 13.3 Deployment Documentation

Refer to:

`docs\10-deployment\INSTALLATION_AND_DEPLOYMENT.md`

### 13.4 Installer Maintenance

Changes to installation scripts should be tested on a clean Windows environment.

Do not assume that a successful installation on the development machine proves fresh-machine compatibility.

---

## 14. Development Workflow

### 14.1 Understand Before Changing

Before modifying code:

1. Identify the relevant file.
2. Inspect existing implementation.
3. Identify dependent services.
4. Understand the current data flow.
5. Determine the expected behaviour.

### 14.2 Implement Changes

- Make focused changes.
- Follow existing naming conventions.
- Avoid unnecessary duplication.
- Preserve existing behaviour unless intentionally changing it.
- Handle failure cases.

### 14.3 Validate Changes

After implementation:

1. Check syntax.
2. Run relevant backend checks.
3. Build the frontend if affected.
4. Test API behaviour.
5. Test the user workflow.
6. Check database integrity where relevant.
7. Review error output.

### 14.4 Documentation

Update related documentation when changing:

- API endpoints.
- Database models.
- Installation procedures.
- Security behaviour.
- User workflows.
- Processing architecture.

---

## 15. Testing and Quality Assurance

### 15.1 Testing Strategy

Testing should cover:

- Backend functionality.
- Frontend behaviour.
- API integration.
- Database operations.
- Source validation.
- File uploads.
- Transcription.
- Clip generation.
- Rendering.
- Installer behaviour.
- Data persistence.

### 15.2 Test Documentation

Testing documentation is maintained in:

- `docs\08-testing\TEST_STRATEGY_AND_PLAN.md`
- `docs\08-testing\TEST_CASES.md`

### 15.3 Test Status

Test cases must be marked according to actual execution results.

Do not report unexecuted tests as passed.

### 15.4 Regression Testing

After major changes, verify important existing workflows to ensure that previously working features have not been broken.

---

## 16. Git and Version Control

### 16.1 Repository

Git is used for source code version control.

### 16.2 Branch and Commit Practices

Recommended practices:

- Use meaningful commit messages.
- Keep unrelated changes separate.
- Review modified files before committing.
- Avoid committing temporary runtime files.
- Avoid committing user project data.
- Keep sensitive credentials out of the repository.

### 16.3 Before Pushing

Verify:

1. Intended files are changed.
2. No sensitive data is included.
3. No unnecessary generated files are included.
4. Relevant checks have completed.
5. The commit message accurately describes the changes.

---

## 17. Security and Privacy Considerations

Development must follow the security principles in:

`docs\09-security-privacy\SECURITY_AND_PRIVACY.md`

Important requirements include:

- Localhost binding.
- Source URL validation.
- File upload restrictions.
- Filesystem path validation.
- Database backup protection.
- Dependency verification.
- Safe error handling.
- Persistent user data protection.

---

## 18. Performance Considerations

The application should be developed with resource limitations in mind.

Important factors include:

- CPU usage.
- Available RAM.
- Disk space.
- Video resolution.
- Source duration.
- Model memory requirements.
- FFmpeg processing time.

Avoid unnecessary concurrent processing that may overwhelm low-resource computers.

---

## 19. Common Development Problems

| Problem | Areas to Inspect |
|---|---|
| Backend import failure | Python environment and module imports |
| API error | Router and service logic |
| Frontend build failure | React code and npm dependencies |
| Database error | Models, migrations and SQLite |
| Transcription failure | Model files and Sherpa-ONNX |
| Rendering failure | FFmpeg and rendering service |
| Missing project media | Storage service and project paths |
| Installer failure | Setup scripts and runtime downloads |
| Processing interruption | Queue and recovery services |

Always inspect the original error before modifying unrelated files.

---

## 20. Future Development Direction

Potential development areas include:

- Caption style and layout improvements.
- Manual Video Editor.
- Project Management and Storage improvements.
- Settings and usability improvements.
- Performance optimization.
- Installer reliability.
- Better processing recovery.
- More comprehensive testing.
- Improved developer diagnostics.

---

## 21. Developer Checklist

Before completing a development task, verify:

- [ ] The change has a clear purpose.
- [ ] Existing code was inspected.
- [ ] Related services were reviewed.
- [ ] Database compatibility was considered.
- [ ] User data is protected.
- [ ] Error handling is appropriate.
- [ ] Relevant checks were executed.
- [ ] Frontend build succeeds when applicable.
- [ ] Documentation was updated.
- [ ] No unverified test is marked as passed.

---

**End of Developer Guide**

*DaniClip Studio — Local-first video clipping workspace.*