# DaniClip Studio

**Local-First AI-Powered Video Clipping Workspace**

DaniClip Studio is a Windows desktop-oriented, locally hosted video processing application designed to transform long-form videos into shorter clips using automatic speech recognition, transcript analysis, visual scene detection, and automated video rendering.

The application runs on the user's computer through a local web interface. Its backend, database, processing pipeline, and generated project files are managed locally.

> **Project Status:** Active Development  
> **Platform:** Windows 10 / Windows 11 (64-bit)  
> **Application Access:** `http://127.0.0.1:8000`

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Application Workflow](#application-workflow)
- [AI and Video Processing](#ai-and-video-processing)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Local Data Storage](#local-data-storage)
- [Privacy and Security](#privacy-and-security)
- [Current Limitations](#current-limitations)
- [Project Documentation](#project-documentation)
- [License and Third-Party Software](#license-and-third-party-software)
- [Developer](#developer)

## Project Overview

DaniClip Studio aims to simplify video clipping by combining automated media processing and local project management in one workspace.

Users can provide a local video file or a supported video URL. The application processes the source, extracts audio, generates a timestamped transcript, analyzes visual scenes, identifies potential highlight moments, and renders selected clips.

The application is designed around a local-first architecture:

- No account registration or login is required.
- The backend runs on the local computer.
- Project data is stored in a local SQLite database.
- Generated media is stored in local project folders.
- AI speech recognition uses a locally installed Parakeet model.

Initial installation requires an internet connection to download runtimes, dependencies, and the speech recognition model. URL-based source acquisition also requires internet access.

## Key Features

### 1. Video Source Intake

- Upload local video files.
- Retrieve supported video URL metadata.
- Download supported online video sources.
- Select download quality: 480p, 720p, or 1080p.
- Track source processing and download status.

Supported source formats include MP4, MOV, MKV, WEBM, M4V, and AVI.

Supported URL platforms include YouTube, Twitch, Kick, Facebook, Instagram, and TikTok, subject to source availability and platform restrictions.

### 2. AI Speech Recognition

- Local Parakeet TDT 0.6B INT8 speech recognition.
- Audio extraction through FFmpeg.
- Audio chunking with silence-aware boundaries.
- Timestamped word-level transcript generation.
- Transcript and word-level data storage.

### 3. Video and Highlight Analysis

- Video duration and resolution analysis.
- Scene-change detection.
- Periodic frame sampling.
- Transcript and visual timeline fusion.
- Heuristic highlight candidate scoring.
- Candidate ranking and non-overlapping clip selection.

Highlight scores are evidence-based heuristics, not predictions of actual social-media virality.

### 4. Automatic Clip Generation

- Configurable clip duration.
- Configurable number of clips.
- Portrait, landscape, and square aspect-ratio settings.
- Automatic clip metadata generation.
- FFmpeg-based video rendering.
- Generated clip storage and preview.

### 5. Caption Rendering

Two caption animation styles are currently exposed in the project creation interface:

- **Pop:** Animated word highlighting with white text, orange emphasis, and black outline.
- **Box:** Compact black caption panel with animated word presentation.

Caption rendering supports word-level timing and configurable visual properties.

### 6. Project Management

- Create and manage projects.
- View project details.
- Track processing activity.
- View generated clips.
- Manage local storage.
- Maintain project-specific media files.

### 7. Data Protection

- Local SQLite database.
- Automatic database backups.
- Backup integrity verification.
- Foreign-key verification.
- Retention of the latest seven automatic backups.
- Interrupted processing-job recovery.

### 8. Installation and Launch

- Windows batch-based installer.
- Portable Python and Node.js runtime support.
- FFmpeg and FFprobe setup.
- Automatic backend dependency installation.
- Frontend production build.
- Parakeet model installation and validation.
- Desktop shortcut creation.

Windows Package Manager (winget) is not required.

## Application Workflow

```text
Local Video / Supported Video URL
              |
              v
       Source Intake
              |
              v
     Project Creation
              |
              v
      Source Acquisition
              |
              v
      Audio Extraction
              |
              v
       Audio Chunking
              |
              v
   Parakeet Speech Recognition
              |
              v
    Original Transcript
              |
              v
      Visual Analysis
              |
              v
  Transcript-Visual Fusion
              |
              v
    Highlight Detection
              |
              v
       Clip Selection
              |
              v
     Caption Preparation
              |
              v
       FFmpeg Rendering
              |
              v
       Generated Clips
```

Processing is managed through a persistent job queue. Job status and progress are stored in the local database.

## AI and Video Processing

### Speech Recognition Model

| Property | Value |
|---|---|
| Engine | Sherpa-ONNX |
| Model | Parakeet TDT |
| Model size | 0.6B |
| Precision | INT8 |
| Language configuration | English |
| Sample rate | 16 kHz |

The model is downloaded and installed locally during setup.

### Highlight Detection

The current highlight detection system combines:

- Transcript-based phrase and dialogue signals.
- Sentence and word timing.
- Scene-change information.
- Visual evidence coverage.
- Candidate duration constraints.
- Overlap filtering and ranking.

**Important:** Visual sampling and scene-change detection do not currently provide semantic understanding of image content. Human review of generated clips remains important.

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | User interface |
| Vite | Frontend build system |
| React Router | Application navigation |
| Tailwind CSS 4 | Styling |
| Lucide React | Icons |

### Backend

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend runtime |
| FastAPI | REST API |
| SQLModel | Database models and ORM |
| SQLAlchemy | Database engine |
| Uvicorn | ASGI server |
| Pydantic | Data validation |

### AI and Media Processing

| Technology | Purpose |
|---|---|
| Sherpa-ONNX | Local speech recognition |
| Parakeet TDT 0.6B INT8 | Speech recognition model |
| NumPy | Numerical processing |
| SoundFile | Audio file handling |
| FFmpeg | Audio/video processing |
| FFprobe | Media metadata |
| yt-dlp | Online video metadata and downloading |

### Database and Storage

- SQLite
- Local project directories
- JSON-based processing and rendering configuration
- SQLite backup API

## System Architecture

DaniClip Studio uses a local client-server architecture.

```text
             Web Browser
                  |
                  v
        React Frontend (Vite)
                  |
             /api requests
                  |
                  v
          FastAPI Backend
                  |
       +----------+----------+
       |          |          |
       v          v          v
    SQLite    Job Queue   Services
       |          |          |
       |          |     +----+------+
       |          |     |           |
       v          v     v           v
   Projects   Processing AI/ASR   FFmpeg
   Settings     Jobs    Analysis  Rendering
       |
       v
  DaniClip-Data
```

### Local Network Binding

The application server is launched on:

`127.0.0.1:8000`

The launcher checks whether an existing DaniClip server is already running before starting another instance.

## Installation

### Requirements

- Windows 10 or Windows 11 (64-bit).
- Internet connection during installation.
- Sufficient disk space for runtimes, dependencies, model files, and video projects.

### First-Time Setup

1. Download or extract the DaniClip Studio project package.
2. Open the extracted project folder.
3. Run `setup.bat`.
4. Allow the installer to download and configure required components.
5. Wait for dependency installation and frontend compilation.
6. Use the Desktop shortcut created by the installer.

### Starting DaniClip Studio

Double-click the Desktop shortcut.

Alternatively, run:

```cmd
scripts\start.bat
```

The browser opens:

`http://127.0.0.1:8000`

Keep the backend console window running while using the application.

## Local Data Storage

Application data is maintained in:

```text
DaniClip-Data/
|
+-- daniclip.db
|
+-- projects/
|   +-- Project ID/
|       +-- source/
|       +-- audio/
|       +-- chunks/
|       +-- temporary/
|       +-- clips/
|       +-- exports/
|
+-- models/
|
+-- backups/
|   +-- automatic/
|
+-- logs/
```

The exact contents depend on installed components and generated project data.

**Important:** Do not delete `DaniClip-Data` when updating or reinstalling DaniClip Studio if existing projects and user data must be preserved.

## Privacy and Security

DaniClip Studio is designed as a local-first application.

- The local web interface binds to the loopback address.
- The database is stored locally.
- Speech recognition is performed using a local model.
- Generated video files are stored locally.
- The installer does not require winget.

Internet access is still required for initial downloads and supported online source acquisition. Online platforms may independently receive requests when their URLs are processed.

Local-first does not mean that every operation is offline or that the application has undergone an independent security audit.

## Current Limitations

The following items are important development boundaries:

| Area | Current status |
|---|---|
| Local video upload | Implemented |
| Supported URL intake | Implemented |
| Local Parakeet transcription | Implemented |
| Word-level transcript storage | Implemented |
| Visual scene detection | Implemented |
| Heuristic highlight detection | Implemented |
| Automatic clip rendering | Implemented |
| Pop and Box captions | Implemented |
| SQLite backup and recovery | Implemented |
| Manual video editor | UI prototype; editing is not fully connected |
| Project editing route | Placeholder |
| Generation settings route | Placeholder |
| Advanced render layouts | Configuration framework exists; Blur Background is the active generation layout |
| Semantic visual AI understanding | Not implemented |
| Automated test suite | Not currently present in the repository's tests folder |
| Cloud AI processing | Not currently implemented |

These limitations may change as development progresses.

## Project Documentation

Detailed project documentation is maintained in the `docs/` directory.

Documentation includes:

- Project overview and planning.
- Product Requirements Document (PRD).
- Software Requirements Specification (SRS).
- System architecture and detailed design.
- UI/UX specifications.
- Database design.
- API reference.
- Testing strategy.
- Security and privacy.
- Installation and deployment.
- Maintenance and developer guides.
- User documentation.
- Project management records.

Documentation describes the current implementation and distinguishes it from proposed future functionality.

## License and Third-Party Software

DaniClip Studio uses third-party open-source libraries and software.

Each dependency remains subject to its respective license and terms.

The installer downloads aria2 version 1.37.0 separately from its official GitHub release. aria2 is licensed under GNU GPL-2.0-or-later.

- aria2 source: https://github.com/aria2/aria2
- aria2 license: https://github.com/aria2/aria2/blob/master/COPYING

Refer to individual dependency projects for their licensing and redistribution requirements.

## Developer

**DaniClip Studio**

Developed by **M.Danish**  
AI Automation & Software Engineer

A local-first video clipping and automation project focused on practical AI-assisted media processing.

---

*DaniClip Studio — Local-first video clipping workspace.*