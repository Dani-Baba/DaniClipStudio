\# User Guide

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | User Guide |
| Version | 1.0 |
| Status | Development |
| Project | DaniClip Studio |
| Application | Local-first Video Clipping Workspace |
| Platform | Windows 10/11 |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Welcome to DaniClip Studio

DaniClip Studio is a local-first video clipping workspace designed to help users turn longer videos into shorter clips.

The application combines video source intake, speech recognition, transcript processing, clip generation, caption configuration and video rendering.

### 1.2 Main Features

The application includes:

- Local video upload.
- Supported video URL intake.
- Project management.
- Automatic speech recognition.
- Transcript-based processing.
- Highlight detection.
- Short clip generation.
- Caption configuration.
- Video rendering.
- Local project storage.

### 1.3 Local-first Processing

DaniClip Studio is designed to perform its main processing operations locally.

Speech recognition uses the Parakeet TDT 0.6B INT8 model through Sherpa-ONNX.

Internet access may still be needed for downloading external videos, retrieving source information and installing application dependencies.

---

## 2. Starting DaniClip Studio

### 2.1 Launch the Application

1. Open the DaniClip Studio installation directory.
2. Run the Desktop shortcut or `scripts\start.bat`.
3. Wait for the local backend to start.
4. Allow the browser to open.
5. Wait for the application interface to load.

### 2.2 Application Access

The local backend runs at:

`127.0.0.1:8000`

The application frontend communicates with the backend through the `/api` route.

### 2.3 If the Application Does Not Open

Check:

- Whether the startup terminal shows errors.
- Whether the backend started successfully.
- Whether port 8000 is available.
- Whether the frontend production build exists.
- Whether required runtime components are available.

---

## 3. Understanding the Workspace

DaniClip Studio provides a workspace for managing video projects and processing media.

The main workflow is:

1. Start a project.
2. Select a video source.
3. Process the source.
4. Review generated clips.
5. Configure captions.
6. Render the final video.

Available screens and controls may change as the application develops.

---

## 4. Creating a Project

### 4.1 Start a New Project

1. Open DaniClip Studio.
2. Navigate to the New Project workflow.
3. Enter the required project information.
4. Select the desired source type.
5. Configure available generation settings.
6. Start the project.

### 4.2 Project Settings

Available generation settings include options for:

- Clip duration.
- Number of clips.
- Output aspect ratio.
- Video layout.
- Processing configuration.

Configured duration choices include:

- 15–30 seconds.
- 30–60 seconds.
- 60–90 seconds.

Configured clip count choices include:

- 3 clips.
- 5 clips.
- 10 clips.

Configured aspect ratios include:

- 9:16.
- 16:9.
- 1:1.

Actual available options depend on the current application interface.

---

## 5. Adding a Video Source

DaniClip Studio supports two main source workflows.

### 5.1 Local Video

To use a local video:

1. Select the local video source option.
2. Choose a video from your computer.
3. Confirm the selected file.
4. Start the processing workflow.

Supported upload extensions include:

- MP4.
- MOV.
- MKV.
- WEBM.
- M4V.
- AVI.

Configured maximum upload size:

5 GB.

### 5.2 Video URL

To use an external video URL:

1. Select the Video URL option.
2. Enter a supported video URL.
3. Allow the application to validate the source.
4. Review the retrieved source information.
5. Continue with the processing workflow.

Configured supported platforms include:

- YouTube.
- Twitch.
- Kick.
- Facebook.
- Instagram.
- TikTok.

External downloading depends on internet connectivity and source platform availability.

---

## 6. Video Processing

### 6.1 Processing Workflow

After selecting a valid source, the application prepares the video for processing.

The workflow may include:

1. Source validation.
2. Source download or local upload handling.
3. Media metadata extraction.
4. Audio preparation.
5. Speech recognition.
6. Transcript processing.
7. Highlight analysis.
8. Clip generation.
9. Clip storage.

### 6.2 Speech Recognition

DaniClip Studio uses:

**Parakeet TDT 0.6B INT8**

Speech recognition runtime:

**Sherpa-ONNX**

Configured processing uses English audio at a 16 kHz sample rate.

### 6.3 Processing Status

Processing jobs may have different statuses, such as:

- Queued.
- Processing.
- Completed.
- Failed.
- Interrupted.

Use the displayed status to understand the current job state.

### 6.4 Interrupted Processing

If the application closes unexpectedly, jobs that were processing may be marked as interrupted during the next startup.

Existing progress information is preserved, but automatic continuation is not currently guaranteed.

---

## 7. Reviewing Generated Clips

### 7.1 Generated Clip Information

Generated clip records are associated with their projects.

The workspace can be used to review generated clip information and available media outputs.

### 7.2 Clip Review

When reviewing a generated clip, consider:

- Whether the intended dialogue is present.
- Whether the clip begins and ends naturally.
- Whether the selected moment makes sense.
- Whether the caption timing is appropriate.
- Whether the video layout is suitable.

### 7.3 Highlight Detection Limitations

Highlight detection uses available transcript and visual signals.

A generated clip is not guaranteed to become viral or receive high engagement.

Human review is recommended before publishing.

---

## 8. Caption Configuration

### 8.1 Caption Purpose

Captions help viewers follow spoken content, particularly when watching short-form videos without sound.

### 8.2 Available Caption Styles

The configured caption style options include:

- Pop.
- Box.

### 8.3 Pop Style

The Pop style is designed for bold, attention-grabbing captions.

The intended visual design includes:

- Poppins ExtraBold typography.
- White text.
- Orange accent colour `#FF7A00`.
- Black outline.
- No caption background.
- Pop animation scale configuration.

### 8.4 Box Style

The Box style uses a compact phrase panel with a black background.

It is intended to improve readability while keeping captions visually organized.

### 8.5 Caption Review

Before rendering, check:

- Text accuracy.
- Word timing.
- Caption position.
- Text readability.
- Font appearance.
- Colour contrast.
- Video layout compatibility.

---

## 9. Video Layouts

Video layout settings control how the source video is presented in the output.

Configured layout choices include:

| Layout | Description |
|---|---|
| Auto Detect | Automatically selects a suitable layout |
| Blur Background | Uses a blurred background to fill the frame |
| Full Screen | Uses a full-frame video presentation |
| Streamer Gameplay | Supports a gameplay-oriented composition |
| Split Screen | Divides the output into multiple visual areas |

The final result depends on the source video and rendering configuration.

---

## 10. Rendering and Output

### 10.1 Rendering

Rendering converts the configured clip into a final video output.

The application uses FFmpeg for media processing and rendering.

### 10.2 Before Rendering

Review:

- Selected clip.
- Caption style.
- Caption timing.
- Video layout.
- Aspect ratio.
- Output quality.
- Available disk space.

### 10.3 Output Formats

Configured aspect ratios include:

- 9:16.
- 16:9.
- 1:1.

Configured quality options include:

- 720p.
- 1080p.

### 10.4 Rendering Failures

If rendering fails:

1. Review the displayed error.
2. Check source media availability.
3. Verify FFmpeg availability.
4. Check available disk space.
5. Review rendering settings.
6. Retry after correcting the problem.

---

## 11. Project Management

### 11.1 Project Storage

Projects and their associated data are stored locally.

The main persistent directory is:

`DaniClip-Data`

### 11.2 Project Persistence

Project records are stored in SQLite.

Database location:

`DaniClip-Data\daniclip.db`

### 11.3 Managing Project Data

Users should avoid manually deleting project files or database records.

Before making major changes, create a separate backup of important project data.

---

## 12. Application Settings

The application provides settings for supported application and processing behaviour.

Available settings depend on the current implementation.

Changes should be reviewed before processing new projects.

---

## 13. Backup and Data Safety

### 13.1 Automatic Database Backup

Automatic database backups are configured to run every 24 hours.

The application retains up to 7 automatic database backups.

Backup directory:

`DaniClip-Data\backups\automatic`

### 13.2 Manual Backup

Before reinstalling or making major changes:

1. Close DaniClip Studio.
2. Copy the `DaniClip-Data` directory.
3. Store the copy separately.
4. Verify that important files are included.

### 13.3 Important Reminder

Automatic database backups do not necessarily include all original video files and generated media.

Maintain separate backups of important media files.

---

## 14. Troubleshooting

### 14.1 Application Will Not Start

Check:

- Startup script.
- Runtime availability.
- Backend startup output.
- Port 8000.
- Frontend build.

### 14.2 Video Upload Fails

Check:

- Supported extension.
- File size.
- File accessibility.
- Available disk space.
- Backend error output.

### 14.3 Video URL Fails

Check:

- URL format.
- Supported platform.
- Internet connection.
- Source availability.
- Platform restrictions.

### 14.4 Transcription Fails

Check:

- Model files.
- Sherpa-ONNX runtime.
- Audio validity.
- Available system memory.
- Backend error output.

### 14.5 Rendering Fails

Check:

- FFmpeg and ffprobe.
- Source video.
- Output directory.
- Available disk space.
- Rendering configuration.

### 14.6 Projects Are Missing

Check:

- Correct installation directory.
- Existing `DaniClip-Data` directory.
- Database file.
- Application startup errors.

Avoid replacing or deleting the database before creating a backup.

---

## 15. Privacy and Security

DaniClip Studio is designed for local single-user operation.

Important privacy principles:

- Project data is stored locally.
- Current speech recognition is designed for local processing.
- The backend binds to localhost.
- The application does not require account registration.
- External source downloading may use internet access.
- The application is not designed as a public multi-user service.

Users should protect their Windows account and local project directory.

---

## 16. Hardware and Performance

Application performance depends on:

- CPU capability.
- Available RAM.
- Storage speed.
- Video resolution.
- Source duration.
- Media complexity.

Large videos and high-resolution rendering may take longer.

For a smoother experience:

- Close unnecessary applications.
- Maintain free disk space.
- Avoid running multiple heavy processing tasks.
- Keep required model and runtime files available.

---

## 17. User Best Practices

Recommended practices:

1. Keep original videos until outputs are verified.
2. Review generated clips before publishing.
3. Check captions for transcription errors.
4. Maintain separate backups.
5. Avoid interrupting active database operations.
6. Keep sufficient disk space.
7. Use supported media formats.
8. Review external video source availability.
9. Keep the application and dependencies maintained.
10. Verify rendered videos before sharing.

---

## 18. Known Limitations

1. Speech recognition is configured for English.
2. Highlight detection does not guarantee viral results.
3. External source downloading depends on internet and platform availability.
4. Large media files can require significant system resources.
5. Interrupted jobs are not guaranteed to resume automatically.
6. Cloud AI is not part of the current processing design.
7. Some application controls and workflows may change during development.

---

## 19. Future User Experience Improvements

Potential improvements include:

- More detailed processing feedback.
- Better clip preview controls.
- Manual video editing.
- Improved project management.
- More flexible caption customization.
- Better recovery for interrupted jobs.
- Additional export configuration.
- Improved usability and performance.

---

**End of User Guide**

*DaniClip Studio — Local-first video clipping workspace.*