# Test Cases Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Software Test Cases |
| Version | 1.0 |
| Status | Not Executed |
| Project | DaniClip Studio |
| Testing Type | Functional, Integration, System and Regression |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document defines individual test cases for verifying the functionality, reliability, performance, and installation of DaniClip Studio.

Each test case describes:

- Test ID.
- Test objective.
- Preconditions.
- Test steps.
- Expected result.
- Actual result.
- Execution status.

### 1.2 Test Case Execution Status

| Status | Meaning |
|---|---|
| Not Run | Test has not been executed |
| Pass | Expected result achieved |
| Fail | Expected result not achieved |
| Blocked | Test cannot proceed |
| Not Applicable | Test does not apply |

### 1.3 Test Environment

- Windows 10 64-bit.
- Python 3.11.
- React 19.
- FastAPI.
- SQLite.
- FFmpeg.
- Sherpa-ONNX.
- Parakeet TDT 0.6B INT8 model.
- Local application runtime.

---

## 2. Application Startup Test Cases

### TC-001: Backend Startup

**Objective:** Verify that the FastAPI backend starts successfully.

**Preconditions:** Backend dependencies are installed.

**Steps:**
1. Open the project directory.
2. Start the backend using the application startup process.
3. Check the backend console.
4. Access the local health endpoint.

**Expected Result:**
- Backend starts without fatal errors.
- Local API responds successfully.
- Backend listens on the configured local address.

**Actual Result:** ____________________

**Status:** Not Run

### TC-002: Frontend Production Build

**Objective:** Verify that the frontend builds successfully.

**Preconditions:** Node.js dependencies are installed.

**Steps:**
1. Open the frontend directory.
2. Run the production build command.
3. Review build output.

**Expected Result:**
- Vite completes the build.
- Production assets are generated.
- No fatal build errors occur.

**Actual Result:** ____________________

**Status:** Not Run

### TC-003: Application Opens in Browser

**Objective:** Verify that the local application opens correctly.

**Preconditions:** Backend and frontend production build are available.

**Steps:**
1. Start DaniClip Studio.
2. Wait for backend readiness.
3. Allow the browser to open.
4. Inspect the application interface.

**Expected Result:**
- Application opens in the browser.
- Main interface loads.
- No blocking frontend error appears.

**Actual Result:** ____________________

**Status:** Not Run

---

## 3. Project Management Test Cases

### TC-004: Create New Project

**Objective:** Verify project creation.

**Preconditions:** Backend and database are running.

**Steps:**
1. Open DaniClip Studio.
2. Navigate to the New Project workflow.
3. Enter valid project information.
4. Submit the project.

**Expected Result:**
- Project is created.
- Project receives a valid identifier.
- Project is stored in SQLite.
- Project appears in the relevant project interface.

**Actual Result:** ____________________

**Status:** Not Run

### TC-005: List Projects

**Objective:** Verify project listing.

**Preconditions:** At least one project exists.

**Steps:**
1. Open the project listing interface.
2. Wait for the project data to load.

**Expected Result:**
- Existing projects are retrieved.
- Project information is displayed correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-006: Retrieve Project Details

**Objective:** Verify individual project retrieval.

**Preconditions:** A valid project exists.

**Steps:**
1. Select an existing project.
2. Open its details.

**Expected Result:**
- Correct project information is displayed.
- No unrelated project data is returned.

**Actual Result:** ____________________

**Status:** Not Run

### TC-007: Update Project

**Objective:** Verify project information updates.

**Preconditions:** A valid project exists.

**Steps:**
1. Open project details.
2. Modify an editable field.
3. Save changes.
4. Reload the project.

**Expected Result:**
- Updated information is saved.
- Changes remain after reloading.

**Actual Result:** ____________________

**Status:** Not Run

### TC-008: Delete Project

**Objective:** Verify project deletion.

**Preconditions:** A test project exists without active processing jobs.

**Steps:**
1. Select the test project.
2. Request deletion.
3. Confirm the operation where required.
4. Check project listing and storage.

**Expected Result:**
- Project deletion follows the backend deletion rules.
- Project no longer appears as an active project.
- Related data is handled safely.

**Actual Result:** ____________________

**Status:** Not Run

### TC-009: Prevent Deletion of Active Project

**Objective:** Verify protection against deleting projects with active jobs.

**Preconditions:** A project has an active processing job.

**Steps:**
1. Open the project.
2. Attempt to delete it.

**Expected Result:**
- Deletion is rejected.
- Active processing data is preserved.

**Actual Result:** ____________________

**Status:** Not Run

---

## 4. Source Intake Test Cases

### TC-010: Retrieve Valid Source Metadata

**Objective:** Verify metadata retrieval for a supported source URL.

**Preconditions:** Internet access is available and the source is accessible.

**Steps:**
1. Open the URL input workflow.
2. Enter a valid supported URL.
3. Request metadata.

**Expected Result:**
- URL validation succeeds.
- Available source metadata is returned.
- Invalid or unavailable metadata is reported appropriately.

**Actual Result:** ____________________

**Status:** Not Run

### TC-011: Reject Invalid Source URL

**Objective:** Verify invalid URL rejection.

**Preconditions:** Application is running.

**Steps:**
1. Enter an invalid URL.
2. Submit the URL.

**Expected Result:**
- Invalid URL is rejected.
- No invalid project or download job is created.

**Actual Result:** ____________________

**Status:** Not Run

### TC-012: Reject Unsupported Domain

**Objective:** Verify source platform restrictions.

**Preconditions:** Application is running.

**Steps:**
1. Enter a URL from an unsupported domain.
2. Submit the URL.

**Expected Result:**
- Unsupported domain is rejected.
- An appropriate error is returned.

**Actual Result:** ____________________

**Status:** Not Run

### TC-013: Create URL-Based Project

**Objective:** Verify project creation from a supported source URL.

**Preconditions:** Valid source URL and internet access.

**Steps:**
1. Enter a supported source URL.
2. Request project creation.
3. Wait for the backend response.
4. Inspect the project and processing job.

**Expected Result:**
- Project is created.
- Download job is created.
- Download operation enters the processing queue.

**Actual Result:** ____________________

**Status:** Not Run

---

## 5. Local Upload Test Cases

### TC-014: Upload Valid MP4 Video

**Objective:** Verify local MP4 upload.

**Preconditions:** A valid MP4 test video is available.

**Steps:**
1. Open the local video workflow.
2. Select the MP4 file.
3. Start upload.
4. Wait for completion.

**Expected Result:**
- File passes validation.
- Upload completes.
- Project is created.
- Source video is stored in project storage.

**Actual Result:** ____________________

**Status:** Not Run

### TC-015: Upload Unsupported File

**Objective:** Verify unsupported extension rejection.

**Preconditions:** A test file with an unsupported extension is available.

**Steps:**
1. Open local upload.
2. Select the unsupported file.
3. Attempt upload.

**Expected Result:**
- File is rejected.
- No invalid project is created.

**Actual Result:** ____________________

**Status:** Not Run

### TC-016: Enforce Maximum Upload Size

**Objective:** Verify upload size restrictions.

**Preconditions:** A file exceeding the configured 5 GB limit is available.

**Steps:**
1. Select the oversized file.
2. Attempt upload.

**Expected Result:**
- Upload is rejected.
- Appropriate error information is displayed.

**Actual Result:** ____________________

**Status:** Not Run

### TC-017: Upload Failure Cleanup

**Objective:** Verify temporary file cleanup after failed upload.

**Preconditions:** A test environment can simulate an upload failure.

**Steps:**
1. Start an upload.
2. Interrupt or simulate a failure.
3. Inspect temporary upload storage.

**Expected Result:**
- Failed upload is not treated as complete.
- Temporary data is cleaned up where possible.
- Existing project data remains intact.

**Actual Result:** ____________________

**Status:** Not Run

---

## 6. Project Settings Test Cases

### TC-018: Save Project Generation Settings

**Objective:** Verify project settings persistence.

**Preconditions:** A valid project exists.

**Steps:**
1. Open project settings.
2. Select supported generation options.
3. Save settings.
4. Reload settings.

**Expected Result:**
- Settings are saved successfully.
- Saved values are retrieved correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-019: Validate Clip Duration

**Objective:** Verify supported duration options.

**Preconditions:** Project settings are accessible.

**Steps:**
1. Select a supported duration.
2. Save settings.
3. Retrieve saved settings.

**Expected Result:**
- Supported values are accepted.
- Unsupported values are rejected.

**Actual Result:** ____________________

**Status:** Not Run

### TC-020: Validate Clip Count

**Objective:** Verify supported clip count options.

**Steps:**
1. Select 3, 5, or 10 clips.
2. Save settings.
3. Retrieve settings.

**Expected Result:**
- Supported values are accepted.
- Invalid values are rejected.

**Actual Result:** ____________________

**Status:** Not Run

### TC-021: Validate Aspect Ratio

**Objective:** Verify video aspect ratio configuration.

**Steps:**
1. Select 9:16.
2. Repeat with 16:9 and 1:1.
3. Save settings.

**Expected Result:**
- Supported aspect ratio values are stored correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-022: Validate Caption Style

**Objective:** Verify caption style selection.

**Steps:**
1. Select Pop.
2. Save settings.
3. Select Box.
4. Save settings again.

**Expected Result:**
- Supported caption styles are accepted.
- Selected configuration is preserved.

**Actual Result:** ____________________

**Status:** Not Run

---

## 7. Transcription Test Cases

### TC-023: Initialize Parakeet Model

**Objective:** Verify local speech recognition model initialization.

**Preconditions:** Required model files and runtime dependencies are installed.

**Steps:**
1. Start a transcription operation.
2. Inspect backend logs.
3. Verify model initialization.

**Expected Result:**
- Model files are located.
- Sherpa-ONNX initializes successfully.
- Transcription can begin.

**Actual Result:** ____________________

**Status:** Not Run

### TC-024: Transcribe English Speech

**Objective:** Verify English speech recognition.

**Preconditions:** A valid video containing clear English speech is available.

**Steps:**
1. Create or select a project.
2. Start transcription.
3. Wait for completion.
4. Retrieve transcript.

**Expected Result:**
- Speech is processed.
- Transcript data is saved.
- Word-level timing information is available where generated.

**Actual Result:** ____________________

**Status:** Not Run

### TC-025: Handle Missing Audio

**Objective:** Verify processing behaviour for a video without usable audio.

**Preconditions:** A valid video without an audio stream is available.

**Steps:**
1. Create a project.
2. Start transcription.
3. Observe processing result.

**Expected Result:**
- Missing audio is handled safely.
- Job reports an appropriate outcome.
- No corrupted transcript is presented as valid output.

**Actual Result:** ____________________

**Status:** Not Run

### TC-026: Handle Missing Model Files

**Objective:** Verify model dependency failure handling.

**Preconditions:** Test environment with a required model file unavailable.

**Steps:**
1. Temporarily use an isolated test installation.
2. Remove or make a required model file unavailable.
3. Attempt transcription.

**Expected Result:**
- Model initialization fails safely.
- An understandable error is recorded.
- Existing project data remains intact.

**Actual Result:** ____________________

**Status:** Not Run

---

## 8. Processing Job Test Cases

### TC-027: Create Processing Job

**Objective:** Verify job creation.

**Preconditions:** Valid project exists.

**Steps:**
1. Start a supported processing operation.
2. Retrieve the created job.

**Expected Result:**
- Job record is created.
- Job is associated with the correct project.
- Initial job state is appropriate.

**Actual Result:** ____________________

**Status:** Not Run

### TC-028: Retrieve Job Progress

**Objective:** Verify processing progress retrieval.

**Preconditions:** A processing job exists.

**Steps:**
1. Start processing.
2. Request job information repeatedly.
3. Observe progress and status.

**Expected Result:**
- Current job information is returned.
- Progress updates are reflected where available.

**Actual Result:** ____________________

**Status:** Not Run

### TC-029: Cancel Eligible Download Job

**Objective:** Verify download cancellation.

**Preconditions:** An active cancellable download job exists.

**Steps:**
1. Start a supported source download.
2. Request cancellation.
3. Retrieve the job status.

**Expected Result:**
- Cancellation is processed where supported.
- Job state reflects the resulting outcome.
- Incomplete download is not treated as a completed source.

**Actual Result:** ____________________

**Status:** Not Run

### TC-030: Recover Interrupted Job

**Objective:** Verify startup recovery of interrupted jobs.

**Preconditions:** A test database contains a job left in a processing state.

**Steps:**
1. Prepare the test state in an isolated environment.
2. Restart the application.
3. Retrieve the job.

**Expected Result:**
- Recovery identifies the interrupted job.
- Job is marked interrupted.
- Existing progress and data are preserved.
- Automatic continuation is not assumed.

**Actual Result:** ____________________

**Status:** Not Run

---

## 9. Clip Generation Test Cases

### TC-031: Generate Clips

**Objective:** Verify clip generation workflow.

**Preconditions:** A project has a valid source video and completed transcript.

**Steps:**
1. Open the project workspace.
2. Start clip generation.
3. Wait for processing.
4. Inspect generated clips.

**Expected Result:**
- Generation job is created.
- Highlight selection is performed.
- Clip records are generated.
- Output files are stored.

**Actual Result:** ____________________

**Status:** Not Run

### TC-032: Validate Generated Clip Metadata

**Objective:** Verify generated clip information.

**Preconditions:** Generated clips exist.

**Steps:**
1. Retrieve generated clips.
2. Inspect metadata.

**Expected Result:**
- Project association is correct.
- Start and end timestamps are valid.
- Clip duration is positive.
- Metadata is stored correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-033: Retrieve Generated Video

**Objective:** Verify generated video access.

**Preconditions:** A generated video file exists.

**Steps:**
1. Open the generated clip.
2. Request its video endpoint.
3. Play the returned video.

**Expected Result:**
- Correct media file is returned.
- Video can be played by a compatible player.

**Actual Result:** ____________________

**Status:** Not Run

### TC-034: Rerender Existing Clip

**Objective:** Verify manual clip rerendering.

**Preconditions:** A generated clip exists with a valid source project.

**Steps:**
1. Open the clip configuration.
2. Modify a supported rendering option.
3. Request rerender.
4. Wait for completion.
5. Inspect the output.

**Expected Result:**
- Rerender operation is initiated.
- Updated configuration is applied where supported.
- Output is generated successfully.

**Actual Result:** ____________________

**Status:** Not Run

---

## 10. Caption and Rendering Test Cases

### TC-035: Render Pop Captions

**Objective:** Verify Pop caption appearance.

**Preconditions:** A valid clip and caption data exist.

**Steps:**
1. Select Pop caption style.
2. Render the clip.
3. Inspect caption appearance and timing.

**Expected Result:**
- Captions are visible.
- Text timing follows the available caption data.
- Text remains readable.

**Actual Result:** ____________________

**Status:** Not Run

### TC-036: Render Box Captions

**Objective:** Verify Box caption appearance.

**Preconditions:** A valid clip and caption data exist.

**Steps:**
1. Select Box caption style.
2. Render the clip.
3. Inspect the output.

**Expected Result:**
- Box caption design is rendered.
- Text is readable.
- Caption timing is correct.

**Actual Result:** ____________________

**Status:** Not Run

### TC-037: Render Without Captions

**Objective:** Verify caption-disabled rendering.

**Preconditions:** A valid project exists.

**Steps:**
1. Disable captions.
2. Generate or rerender a clip.
3. Inspect output.

**Expected Result:**
- Captions are not displayed in the rendered output.

**Actual Result:** ____________________

**Status:** Not Run

### TC-038: Validate FFmpeg Output

**Objective:** Verify rendered video integrity.

**Preconditions:** FFmpeg and ffprobe are available.

**Steps:**
1. Render a test clip.
2. Inspect the output with ffprobe.
3. Play the video.

**Expected Result:**
- Output file exists.
- Video stream is readable.
- Audio stream is valid where expected.
- Video and audio playback are acceptable.

**Actual Result:** ____________________

**Status:** Not Run

---

## 11. Database and Backup Test Cases

### TC-039: Database Integrity

**Objective:** Verify SQLite database integrity.

**Preconditions:** Application database exists.

**Steps:**
1. Run the database integrity check.
2. Run the foreign key check.
3. Inspect results.

**Expected Result:**
- SQLite integrity check passes.
- No unexpected foreign key violations exist.

**Actual Result:** ____________________

**Status:** Not Run

### TC-040: Automatic Backup Creation

**Objective:** Verify automatic database backups.

**Preconditions:** Backup scheduler is configured.

**Steps:**
1. Start the application.
2. Allow the backup scheduler to run or trigger it in a controlled test.
3. Inspect the automatic backup directory.

**Expected Result:**
- Backup file is created.
- Backup is valid.
- Original database remains accessible.

**Actual Result:** ____________________

**Status:** Not Run

### TC-041: Backup Retention

**Objective:** Verify automatic backup retention policy.

**Preconditions:** Multiple test backups exist.

**Steps:**
1. Prepare an isolated backup directory.
2. Execute the retention process.
3. Inspect retained backup files.

**Expected Result:**
- Retention policy keeps the configured maximum of seven automatic backups.
- Newer backups are retained according to policy.

**Actual Result:** ____________________

**Status:** Not Run

### TC-042: Database Migration Safety

**Objective:** Verify backup protection before database migrations.

**Preconditions:** An isolated test database requires a migration.

**Steps:**
1. Prepare a copy of the database.
2. Execute the application startup migration process.
3. Inspect backup and migration results.

**Expected Result:**
- Database safety backup is created before migrations.
- Migration completes or reports a controlled failure.
- Existing data is preserved.

**Actual Result:** ____________________

**Status:** Not Run

---

## 12. Application Settings Test Cases

### TC-043: Retrieve Application Settings

**Objective:** Verify application settings retrieval.

**Preconditions:** Backend and database are running.

**Steps:**
1. Request application settings.
2. Inspect returned values.

**Expected Result:**
- Stored settings are returned correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-044: Update Application Setting

**Objective:** Verify application setting updates.

**Preconditions:** A valid setting key exists or can be created.

**Steps:**
1. Update a setting.
2. Retrieve the setting again.

**Expected Result:**
- Updated value is persisted.
- Retrieved value matches the saved value.

**Actual Result:** ____________________

**Status:** Not Run

---

## 13. Installer Test Cases

### TC-045: Fresh Windows Installation

**Objective:** Verify installation on a clean Windows environment.

**Preconditions:** Clean Windows 10 64-bit test environment.

**Steps:**
1. Obtain the installer package.
2. Run `setup.bat`.
3. Follow installation instructions.
4. Wait for installation completion.

**Expected Result:**
- Required runtimes are installed.
- Backend dependencies are installed.
- Frontend build completes.
- ASR model validation succeeds.
- Installation completes without Winget.

**Actual Result:** ____________________

**Status:** Not Run

### TC-046: Install on Non-System Drive

**Objective:** Verify custom installation directory support.

**Preconditions:** A secondary drive has sufficient free space.

**Steps:**
1. Place or extract the installer on a non-system drive.
2. Run the installer.
3. Complete installation.
4. Inspect runtime and data paths.

**Expected Result:**
- Installation uses the selected location.
- Paths are resolved correctly.
- Application starts successfully.

**Actual Result:** ____________________

**Status:** Not Run

### TC-047: Reinstall Without Losing Existing Data

**Objective:** Verify preservation of project data during reinstall.

**Preconditions:** Existing DaniClip-Data contains test project data.

**Steps:**
1. Back up test data.
2. Run the supported reinstall process.
3. Start the application.
4. Inspect existing projects.

**Expected Result:**
- Existing user data is preserved.
- Existing database remains accessible.
- Application starts correctly.

**Actual Result:** ____________________

**Status:** Not Run

### TC-048: Verify Runtime Checksums

**Objective:** Verify downloaded runtime integrity.

**Preconditions:** Installer can download required runtime packages.

**Steps:**
1. Run installer.
2. Inspect runtime verification.
3. Check download failure behaviour using an isolated test.

**Expected Result:**
- Supported runtime packages pass checksum verification.
- Invalid packages are rejected.
- Installation does not silently use corrupted downloads.

**Actual Result:** ____________________

**Status:** Not Run

### TC-049: Verify Desktop Shortcut

**Objective:** Verify desktop shortcut functionality.

**Preconditions:** Installation completed successfully.

**Steps:**
1. Inspect the Desktop.
2. Open the DaniClip Studio shortcut.
3. Observe application startup.

**Expected Result:**
- Shortcut points to the application startup script.
- Application starts.
- Browser opens the local application.

**Actual Result:** ____________________

**Status:** Not Run

---

## 14. Security and Privacy Test Cases

### TC-050: Verify Local Backend Binding

**Objective:** Verify local-only backend binding.

**Preconditions:** Application backend is running.

**Steps:**
1. Inspect backend startup configuration.
2. Verify the listening address.

**Expected Result:**
- Backend listens on `127.0.0.1`.
- It is not intentionally exposed on all network interfaces.

**Actual Result:** ____________________

**Status:** Not Run

### TC-051: Reject Path Traversal

**Objective:** Verify media path validation.

**Preconditions:** Test environment with controlled invalid path requests.

**Steps:**
1. Submit an invalid path traversal attempt through an applicable media operation.
2. Inspect the response.
3. Verify filesystem access.

**Expected Result:**
- Unsafe path is rejected.
- Files outside permitted project storage are not exposed.

**Actual Result:** ____________________

**Status:** Not Run

### TC-052: Verify Source URL Validation

**Objective:** Verify protection against unsafe source URLs.

**Preconditions:** Backend is running.

**Steps:**
1. Submit URLs containing embedded credentials.
2. Submit URLs with unsupported custom ports.
3. Submit unsupported URL schemes.
4. Inspect responses.

**Expected Result:**
- Unsafe URL patterns are rejected.
- Only supported HTTP(S) source URLs proceed to validation.

**Actual Result:** ____________________

**Status:** Not Run

---

## 15. Test Execution Summary

| Category | Planned Test Cases |
|---|---:|
| Application Startup | 3 |
| Project Management | 6 |
| Source Intake | 4 |
| Local Upload | 4 |
| Project Settings | 5 |
| Transcription | 4 |
| Processing Jobs | 4 |
| Clip Generation | 4 |
| Caption and Rendering | 4 |
| Database and Backup | 4 |
| Application Settings | 2 |
| Installer | 5 |
| Security and Privacy | 3 |
| **Total** | **52** |

### 15.1 Execution Record

| Metric | Count |
|---|---:|
| Total Test Cases | 52 |
| Passed | 0 |
| Failed | 0 |
| Blocked | 0 |
| Not Run | 52 |

These are initial planning values. Update them after actual test execution.

---

## 16. Test Evidence

Evidence may include:

- CMD output.
- Backend logs.
- Frontend build output.
- Browser screenshots.
- API responses.
- Database integrity results.
- FFmpeg and ffprobe output.
- Installer logs.
- Generated video files.
- Backup verification results.

Evidence should be stored in an organized testing directory when the test execution workflow is established.

---

## 17. Final Testing Acceptance

DaniClip Studio should be considered ready for release only after:

1. Critical workflows pass.
2. No unresolved critical defects remain.
3. High-severity defects are resolved or formally accepted.
4. Database integrity is verified.
5. Video rendering is validated.
6. Transcription is validated.
7. Installer succeeds in a clean environment.
8. Existing user data survives supported reinstall procedures.
9. Local-first privacy requirements are verified.
10. Test results and known limitations are documented.

---

**End of Test Cases Document**

*DaniClip Studio — Local-first video clipping workspace.*