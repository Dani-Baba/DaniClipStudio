# Installation and Deployment Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Installation and Deployment |
| Version | 1.0 |
| Status | Development |
| Project | DaniClip Studio |
| Platform | Windows 10/11 64-bit |
| Deployment Model | Local-first |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document explains how to install, configure, launch, update, troubleshoot and maintain DaniClip Studio on a Windows computer.

It covers:

- System requirements.
- Installer structure.
- Runtime installation.
- Application startup.
- Local data storage.
- Reinstallation.
- Development setup.
- Deployment verification.
- Troubleshooting.

### 1.2 Deployment Overview

DaniClip Studio is distributed as a lightweight Windows application package.

The installer downloads and prepares the required runtime components instead of including large runtime packages directly inside the project ZIP.

The application is designed to operate locally on the user's computer.

---

## 2. System Requirements

### 2.1 Minimum Environment

| Component | Requirement |
|---|---|
| Operating System | Windows 10/11 64-bit |
| Python | Portable Python 3.11 runtime |
| Node.js | Portable Node.js runtime |
| FFmpeg | FFmpeg with ffprobe |
| Database | SQLite |
| Backend | FastAPI |
| Frontend | React and Vite |
| Internet | Required for installation and external source downloads |
| Storage | Sufficient space for runtime, models, videos and generated clips |

Actual performance depends on the CPU, available RAM, storage speed, media resolution and video duration.

### 2.2 Development Environment

The development environment uses:

- Python 3.11.
- Node.js.
- npm.
- FFmpeg.
- Git.
- FastAPI.
- SQLModel.
- React.
- Vite.

---

## 3. Installer Architecture

### 3.1 Installation Package

The distribution package includes the application source and installation instructions.

Main installer entry point:

`setup.bat`

The installer prepares the application environment and required dependencies.

### 3.2 Portable Runtime Structure

The application-managed runtime uses the following directory structure:

```text
DaniClipStudio/
│
├── Runtime/
│   ├── Python311/
│   ├── node/
│   ├── ffmpeg/
│   │   └── bin/
│   └── .daniclip-downloads/
│
├── backend/
├── frontend/
├── scripts/
├── docs/
├── DaniClip-Data/
├── setup.bat
└── README.txt
```

The actual project may contain additional files and directories.

### 3.3 Runtime Isolation

The installer uses application-managed runtime locations.

It is designed to avoid requiring Microsoft App Installer or Winget.

It also avoids modifying the system PATH as part of the normal runtime setup.

---

## 4. Installation Procedure

### 4.1 Download the Project

1. Open the DaniClip Studio GitHub repository.
2. Download the project ZIP.
3. Extract the ZIP to a suitable drive.
4. Open the extracted project directory.
5. Locate `setup.bat`.

### 4.2 Run the Installer

1. Double-click `setup.bat`.
2. Allow the installer to execute.
3. Follow the displayed installation progress.
4. Wait for runtime downloads and dependency preparation.
5. Review any installation errors.
6. Confirm that the installer reports successful completion.

Administrator privileges should not be assumed necessary for the normal installation process.

### 4.3 Installation Stages

The installer performs the following major operations:

1. Initialize installation paths.
2. Check the installation environment.
3. Prepare portable Python.
4. Prepare portable Node.js.
5. Prepare FFmpeg and ffprobe.
6. Verify runtime downloads.
7. Prepare the Parakeet ASR model.
8. Install required backend dependencies.
9. Install required frontend dependencies.
10. Build the frontend.
11. Complete installation.

The installer includes download validation and retry handling where configured.

### 4.4 Runtime Versions

The configured portable runtime targets include:

| Component | Configured Version |
|---|---|
| Python | 3.11.18 |
| Node.js | v24.24.0 |
| FFmpeg | 9.1 Essentials |
| ASR Model | Parakeet TDT 0.6B INT8 |

These versions describe the configured installer targets and may change in future releases.

---

## 5. First Application Launch

### 5.1 Desktop Shortcut

After successful installation, the installer is designed to provide a Desktop shortcut.

The shortcut launches the application through:

`scripts\start.bat`

### 5.2 Startup Process

The startup script prepares the application runtime environment and starts the local backend.

The backend uses:

`127.0.0.1:8000`

The browser is opened to access the local application interface.

### 5.3 Startup Verification

Confirm the following:

- The application window loads in the browser.
- The backend starts without errors.
- The frontend is available.
- API communication works.
- Database access succeeds.
- Required runtime components are available.

---

## 6. Application Architecture After Installation

### 6.1 Frontend

Technology:

- React.
- Vite.

The frontend provides the user interface and communicates with the backend using the `/api` route.

### 6.2 Backend

Technology:

- Python.
- FastAPI.
- SQLModel.

The backend manages:

- Project creation.
- Source intake.
- Media uploads.
- Processing jobs.
- Transcription.
- Clip generation.
- Caption operations.
- Rendering.
- Database operations.

### 6.3 Database

Database location:

`DaniClip-Data\daniclip.db`

Database engine:

SQLite.

### 6.4 Local AI Runtime

Speech recognition uses:

- Sherpa-ONNX.
- Parakeet TDT 0.6B INT8.
- 16 kHz audio processing.

### 6.5 Media Runtime

FFmpeg and ffprobe are used for media probing, processing and rendering.

---

## 7. Data Storage and Persistence

### 7.1 Persistent Data Directory

The main persistent data directory is:

`DaniClip-Data`

It stores application-managed project data.

### 7.2 Reinstallation Protection

The installer is designed to preserve an existing `DaniClip-Data` directory during reinstallation.

Users should still create an independent backup before reinstalling or making major changes.

### 7.3 Database Backups

Automatic database backups are stored in:

`DaniClip-Data\backups\automatic`

Configured backup schedule:

- Every 24 hours.
- Retain 7 automatic backups.

These backups primarily protect database records. They should not be treated as a complete backup of all original videos and generated media.

---

## 8. Updating and Reinstallation

### 8.1 Application Update

Before updating:

1. Close DaniClip Studio.
2. Back up important project data.
3. Obtain the updated application package.
4. Follow the applicable installation instructions.
5. Launch the application.
6. Verify database and project access.

### 8.2 Reinstallation

When reinstalling:

1. Close the application.
2. Keep the existing `DaniClip-Data` directory.
3. Run the installer using the intended project location.
4. Allow required runtime and dependency checks.
5. Launch the application.
6. Confirm that previous projects remain available.

### 8.3 Installation Location

The application is designed to support installation on different drive letters, including D:, E: and F:.

The installer should resolve paths relative to its own location rather than assuming a fixed drive.

---

## 9. Development Deployment

### 9.1 Repository Location

Example development directory:

`D:\DaniClipStudio`

### 9.2 Backend Development

Open CMD and navigate to the backend directory:

```cmd
cd /d D:\DaniClipStudio\backend
```

Activate the virtual environment:

```cmd
.venv\Scripts\activate
```

Start the backend using the project's configured development command.

The backend application entry point is:

`app.main`

### 9.3 Frontend Development

Open another CMD window:

```cmd
cd /d D:\DaniClipStudio\frontend
```

Start the frontend development server using the project's configured npm script.

The frontend Vite configuration proxies `/api` requests to:

`http://127.0.0.1:8000`

### 9.4 Production Frontend Build

The frontend production build is generated using the configured Vite build script.

The backend serves the generated frontend from:

`frontend/dist`

A missing frontend build can prevent the production interface from loading correctly.

---

## 10. Deployment Verification

After installation, verify the following areas.

| ID | Verification Item | Expected Result |
|---|---|---|
| DEP-001 | Installer starts | Setup process launches |
| DEP-002 | Python runtime | Python is available |
| DEP-003 | Node runtime | Node.js and npm are available |
| DEP-004 | FFmpeg | FFmpeg and ffprobe execute |
| DEP-005 | ASR model | Required model files pass validation |
| DEP-006 | Backend dependencies | Required packages are available |
| DEP-007 | Frontend dependencies | Required packages are available |
| DEP-008 | Frontend build | Production build completes |
| DEP-009 | Backend startup | Local API starts |
| DEP-010 | Browser launch | Application interface opens |
| DEP-011 | Database | SQLite database is accessible |
| DEP-012 | Project persistence | Existing projects remain accessible |
| DEP-013 | Reinstallation | Persistent data is preserved |
| DEP-014 | Runtime isolation | Application runtime is used |

A verification item should only be marked passed after an actual test.

---

## 11. Troubleshooting

### 11.1 Installer Does Not Start

Possible causes:

- Corrupted ZIP extraction.
- Windows security restrictions.
- Missing installer files.
- Incorrect folder permissions.

Recommended actions:

1. Re-extract the ZIP.
2. Confirm that `setup.bat` exists.
3. Check Windows security notifications.
4. Run the installer again.

### 11.2 Runtime Download Failure

Possible causes:

- Internet interruption.
- Slow connection.
- Remote server unavailable.
- Checksum mismatch.
- Insufficient disk space.

Recommended actions:

1. Check the internet connection.
2. Check available disk space.
3. Review installer error messages.
4. Retry the installation.

### 11.3 Backend Does Not Start

Possible causes:

- Missing Python dependency.
- Invalid runtime path.
- Database access failure.
- Port 8000 already in use.

Review the backend startup output before changing configuration.

### 11.4 Frontend Does Not Load

Possible causes:

- Missing production build.
- Frontend build failure.
- Backend unavailable.
- Incorrect API proxy configuration.

Verify the frontend build and backend startup.

### 11.5 Transcription Failure

Possible causes:

- Missing model files.
- Invalid media input.
- Unsupported or damaged audio.
- Insufficient system resources.
- Runtime dependency failure.

Verify model files and backend logs.

### 11.6 Rendering Failure

Possible causes:

- FFmpeg unavailable.
- Unsupported media.
- Insufficient disk space.
- Invalid rendering configuration.
- Processing interruption.

Verify FFmpeg and available storage.

---

## 12. Deployment Security

The deployment process should follow these principles:

- Use trusted project distribution sources.
- Validate downloaded runtime packages.
- Avoid unnecessary system PATH modifications.
- Keep application data in its designated directory.
- Restrict backend binding to localhost.
- Preserve database backups.
- Avoid running unknown scripts.
- Review installation errors before continuing.

The application is designed for local single-user use, not unrestricted public deployment.

---

## 13. Deployment Limitations

Current deployment limitations include:

1. Internet access is required for initial runtime and dependency downloads.
2. External video sources may require internet access.
3. Performance depends on the user's hardware.
4. Large video files require substantial storage.
5. Interrupted processing jobs are marked interrupted rather than guaranteed to resume automatically.
6. Automatic database backups do not replace complete media backups.
7. Public multi-user deployment requires additional security work.
8. Runtime and dependency versions may change between releases.

---

## 14. Future Deployment Improvements

Potential future improvements:

- Signed installer distribution.
- Improved update management.
- More comprehensive installation diagnostics.
- Automated deployment verification.
- Better recovery after interrupted installation.
- Complete application backup and restore workflow.
- Runtime vulnerability checks.
- Installer compatibility testing across clean Windows installations.
- Documented release and rollback procedures.

---

## 15. Deployment Acceptance Criteria

A deployment can be considered successful when:

- The installer completes without unresolved critical errors.
- Required runtimes are available.
- The ASR model passes validation.
- Backend dependencies are installed.
- Frontend production build succeeds.
- The backend starts on localhost.
- The browser opens the application.
- Database access works.
- A project can be created.
- The application can process supported media.
- Existing user data is preserved during a tested reinstall.

---

**End of Installation and Deployment Document**

*DaniClip Studio — Local-first video clipping workspace.*