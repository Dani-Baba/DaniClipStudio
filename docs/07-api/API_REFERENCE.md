# API Reference Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | API Reference |
| Version | 1.0 |
| Status | Development |
| API Framework | FastAPI |
| API Version | 0.1.0 |
| Base Path | `/api` |
| Database | SQLite |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document describes the HTTP API provided by the DaniClip Studio backend.

It defines:

- API architecture.
- Base URL and routing.
- Available endpoints.
- HTTP methods.
- Request and response behaviour.
- Validation.
- Error handling.
- Frontend integration.
- Processing workflows.

### 1.2 API Objectives

The API provides communication between the React frontend and the local FastAPI backend.

Its responsibilities include:

1. Project management.
2. Video source intake.
3. Local video uploads.
4. Project generation settings.
5. Processing job management.
6. Speech transcription.
7. Clip generation.
8. Generated clip management.
9. Caption management.
10. Application settings.
11. Rendering template management.

---

## 2. API Technology

| Component | Technology |
|---|---|
| Backend framework | FastAPI |
| Language | Python |
| Data validation | Pydantic |
| ORM | SQLModel |
| Database | SQLite |
| ASGI server | Uvicorn |
| Media processing | FFmpeg |
| Source downloading | yt-dlp |
| Local speech recognition | Sherpa-ONNX |

### 2.1 API Base URL

Default local backend:

`http://127.0.0.1:8000`

API prefix:

`/api`

Example:

`http://127.0.0.1:8000/api/`

The frontend uses `/api` as its API base path through the Vite development proxy or the application's local serving configuration.

### 2.2 API Accessibility

The backend is configured to listen on:

`127.0.0.1:8000`

This keeps the normal application API bound to the local machine rather than exposing it as a public network service.

---

## 3. API Router Architecture

The backend registers the following routers:

| Router | Responsibility |
|---|---|
| `projects.py` | Project CRUD and project media |
| `project_settings.py` | Project generation settings |
| `processing_jobs.py` | Processing job operations |
| `generated_clips.py` | Generated clip management |
| `app_settings.py` | Application configuration |
| `source_intake.py` | URL metadata and project creation |
| `local_upload.py` | Local video uploads |
| `captions.py` | Transcripts and caption tracks |
| `render_templates.py` | Rendering template management |

Main registration file:

`backend/app/main.py`

All application routers are mounted under `/api`.

---

## 4. General API Conventions

### 4.1 HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve information |
| POST | Create records or start operations |
| PUT | Replace or save configuration |
| PATCH | Partially update information |
| DELETE | Delete supported resources |

### 4.2 Request Formats

The API uses:

- JSON for structured request data.
- Multipart form data for local video uploads.
- URL path parameters for resource identifiers.
- Query parameters for filtering and selection.

### 4.3 Response Formats

Most structured API responses use JSON.

Media endpoints may return binary video or image content.

### 4.4 Resource Identifiers

Project, job, transcript, and clip identifiers are used to identify individual application records.

Clients should use identifiers returned by the backend instead of assuming sequential IDs.

---

## 5. Health and System Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/` | API root information |
| GET | `/health` | Health check |
| GET | `/api/health` | API health check |
| GET | `/database-check` | Database verification |
| GET | `/api/database-check` | API database verification |

These endpoints help verify backend availability and database connectivity.

---

## 6. Project API

**Router:** `projects.py`

Base path:

`/api/projects/`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/projects/` | List projects |
| POST | `/api/projects/` | Create project |
| GET | `/api/projects/{id}` | Retrieve project |
| PATCH | `/api/projects/{id}` | Update project |
| DELETE | `/api/projects/{id}` | Delete project |
| GET | `/api/projects/{id}/source-video` | Retrieve project source video |
| GET | `/api/projects/{id}/thumbnail` | Retrieve project thumbnail |

### 6.1 Project Creation

The project creation endpoint accepts project information and creates a project record.

Project data includes relevant fields such as:

- Name.
- Description.
- Source type.
- Source path or URL.
- Project status.

### 6.2 Project Update

The PATCH endpoint updates supported project fields.

### 6.3 Project Deletion

Project deletion is subject to application safety rules.

Important behaviour:

- Deletion is rejected when active processing jobs exist.
- Related database records are handled through controlled deletion logic.
- Project filesystem data is handled through quarantine operations.

---

## 7. Source Intake API

**Router:** `source_intake.py`

Base path:

`/api/source-intake/`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/source-intake/metadata` | Retrieve source URL metadata |
| POST | `/api/source-intake/project` | Create a URL-based project and download job |

### 7.1 Metadata Request

The metadata endpoint accepts a source URL.

The backend validates the URL and retrieves available metadata using yt-dlp.

Supported platform domains include:

- YouTube.
- Twitch.
- Kick.
- Facebook.
- Instagram.
- TikTok.

### 7.2 URL Project Creation

The project endpoint:

1. Validates the submitted URL.
2. Checks source metadata.
3. Creates the project.
4. Creates a download processing job.
5. Enqueues the download operation.

Exact request and response field names must follow the active Pydantic schemas.

---

## 8. Local Upload API

**Router:** `local_upload.py`

Base path:

`/api/local-upload/`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/local-upload/projects/` | Upload a local video and create a project |

### 8.1 Upload Behaviour

The endpoint:

- Accepts multipart form data.
- Validates the file extension.
- Enforces the maximum upload size.
- Streams uploaded data in chunks.
- Creates the project record.
- Moves the uploaded source into project storage.
- Attempts thumbnail generation.

### 8.2 Supported File Extensions

- MP4
- MOV
- MKV
- WEBM
- M4V
- AVI

Maximum configured upload size:

5 GB.

### 8.3 Upload Failure Handling

Incomplete uploads should not be treated as successful projects.

Temporary upload data is cleaned up where possible when an operation fails.

---

## 9. Project Settings API

**Router:** `project_settings.py`

Base path:

`/api/projects/{id}/settings/`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/projects/{id}/settings/` | Retrieve project settings |
| PUT | `/api/projects/{id}/settings/` | Create or update project settings |
| PATCH | `/api/projects/{id}/settings/` | Partially update supported settings |

### 9.1 Supported Settings

| Setting | Available Values |
|---|---|
| Clip duration | 15–30, 30–60, 60–90 |
| Number of clips | 3, 5, 10 |
| Video format | 9:16, 16:9, 1:1 |
| Caption language | English |
| Captions | Enabled / Disabled |
| Caption style | Pop / Box |
| Export quality | 720p / 1080p |
| Generation options | Titles, descriptions, tags |

Rendering configuration is stored through the project's render configuration data.

### 9.2 Validation

The backend validates supported settings before saving them.

Unsupported configuration values should be rejected rather than silently accepted.

---

## 10. Processing Jobs API

**Router:** `processing_jobs.py`

Base path:

`/api/processing-jobs/`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/processing-jobs/` | List processing jobs |
| POST | `/api/processing-jobs/` | Create a supported processing job |
| GET | `/api/processing-jobs/{id}` | Retrieve job information |
| PATCH | `/api/processing-jobs/{id}` | Update permitted job fields |
| POST | `/api/processing-jobs/{id}/cancel` | Request job cancellation |

The job listing endpoint supports filtering by project ID.

### 10.1 Transcription Endpoint

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/processing-jobs/projects/{id}/transcription` | Start project transcription |

### 10.2 Clip Generation Endpoint

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/processing-jobs/projects/{id}/generate` | Start clip generation |

### 10.3 Clip Rerender Endpoint

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/processing-jobs/projects/{projectId}/clips/{clipId}/rerender` | Rerender an existing clip |

### 10.4 Processing Job Lifecycle

The application uses job states such as:

- Queued.
- Processing.
- Completed.
- Failed.
- Interrupted.

The precise transition rules are controlled by backend processing logic.

### 10.5 Duplicate Job Protection

The backend checks for existing active generation or rerender operations before creating additional operations where applicable.

### 10.6 Cancellation

Cancellation is currently supported for eligible download jobs.

It should not be assumed that every processing job type can be cancelled.

### 10.7 Progress Information

Job records can provide:

- Status.
- Progress.
- Total clips.
- Completed clips.
- Error information.
- Start and completion timestamps.

---

## 11. Generated Clips API

**Router:** `generated_clips.py`

Base path:

`/api/generated-clips/`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/generated-clips/` | List generated clips |
| GET | `/api/generated-clips/{id}` | Retrieve clip details |
| GET | `/api/generated-clips/{id}/video` | Retrieve generated video |
| POST | `/api/generated-clips/` | Create a supported clip record |
| PATCH | `/api/generated-clips/{id}` | Update clip metadata |
| DELETE | `/api/generated-clips/{id}` | Delete a clip record |

The list endpoint supports filtering by project ID.

### 11.1 Clip Information

Generated clip records contain information such as:

- Project ID.
- Processing job ID.
- Title.
- Description.
- Tags.
- Start and end timestamps.
- Duration.
- Caption settings.
- Layout.
- Video format.
- Export quality.
- Rendering configuration.
- File path.
- Status.

The actual video file is stored in local project storage.

---

## 12. Caption API

**Router:** `captions.py`

### 12.1 Original Transcript Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/captions/projects/{id}/transcripts` | List project transcripts |
| GET | `/api/captions/transcripts/{id}` | Retrieve transcript details |

### 12.2 Caption Track Operations

The caption router also provides operations to:

- Create caption tracks.
- Retrieve caption tracks.
- List project caption tracks.
- Update caption tracks.
- Edit caption segments.
- Add caption segments.
- Delete caption segments.

Exact route paths and request schemas for these operations should be verified against the active `captions.py` router before generating client integrations.

### 12.3 Transcript Separation

Original transcript data and editable caption-track data are stored separately.

Editing captions should not overwrite the original speech recognition output.

### 12.4 Revision Tracking

Caption tracks maintain a revision field.

This supports revision updates but does not represent a complete historical undo system.

---

## 13. Application Settings API

**Router:** `app_settings.py`

Base path:

`/api/app-settings/`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/app-settings/` | List application settings |
| GET | `/api/app-settings/{key}` | Retrieve an individual setting |
| PUT | `/api/app-settings/{key}` | Create or update a setting |
| DELETE | `/api/app-settings/{key}` | Delete a setting |

Settings are stored as key-value records.

Rendering template configuration also uses application settings storage.

---

## 14. Rendering Templates API

**Router:** `render_templates.py`

The rendering template router provides operations for:

- Listing built-in and custom templates.
- Retrieving template information.
- Retrieving the default template.
- Creating custom templates.
- Updating custom templates.
- Deleting custom templates.
- Selecting the default template.

### 14.1 Template Storage

Custom templates are stored through application settings.

Current storage keys include:

- `render_custom_templates_v1`
- `render_default_template_id`

Current default template identifier:

`daniclip_default`

Maximum custom templates:

30.

Built-in templates are immutable through custom-template management operations.

### 14.2 Rendering Limitations

Template configuration availability does not mean every layout is active in the rendering engine.

Current generation rendering normalizes the output layout to Blur Background.

---

## 15. Frontend API Integration

**File:** `frontend/src/services/api.js`

The frontend centralizes HTTP communication through the API service.

### 15.1 Integrated Operation Groups

The current API helper includes operations for:

- Backend status.
- Projects.
- Project media.
- Source metadata.
- URL-based project creation.
- Local video uploads.
- Project generation settings.
- Processing jobs.
- Job cancellation.
- Transcription.
- Clip generation.
- Transcripts.
- Generated clips.
- Clip video retrieval.
- Clip updates and deletion.
- Clip rerendering.
- Application settings.

### 15.2 Integration Gaps

The backend provides caption-track and rendering-template operations, but the main frontend API helper does not currently expose all these operations.

Future frontend integration should be implemented and tested separately.

Backend endpoint availability must not be interpreted as complete frontend functionality.

---

## 16. Error Handling

The API should return appropriate HTTP status codes and structured error information.

Common HTTP status categories:

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created, where applicable |
| 204 | Successful operation with no response body |
| 400 | Invalid request or operation |
| 404 | Resource not found |
| 409 | Conflicting operation or resource state |
| 413 | Request too large |
| 422 | Request validation failure |
| 500 | Internal server error |
| 503 | Service temporarily unavailable |

Actual endpoint behaviour depends on its implementation.

### 16.1 Error Response Principles

Error responses should:

- Explain the failed operation.
- Avoid exposing sensitive filesystem details.
- Provide enough information for frontend handling.
- Preserve existing valid data.
- Avoid reporting success after failed processing.

### 16.2 Processing Errors

Processing failures should be reflected in the associated job status and error information where available.

---

## 17. API Security

The API is designed for local single-user access.

Security requirements:

- Bind the backend to the loopback interface.
- Validate uploaded file types.
- Enforce upload size limits.
- Validate external source URLs.
- Reject unsafe URL structures.
- Prevent path traversal.
- Validate project media paths.
- Avoid exposing secrets in API responses.
- Avoid unnecessary logging of sensitive information.

The source metadata service restricts supported hostnames and rejects unsupported URL patterns, embedded credentials, and custom ports.

The API does not require account authentication in the current single-user architecture.

---

## 18. API Performance

Performance guidelines:

- Keep HTTP request handlers lightweight.
- Delegate expensive media operations to background processing.
- Avoid synchronous long-running work in request handlers.
- Return job information for asynchronous operations.
- Use filtered database queries.
- Avoid repeatedly transferring large media files.
- Use progress polling at reasonable intervals.

The processing queue currently uses a single worker.

---

## 19. API Testing Requirements

| Test ID | Test Scenario |
|---|---|
| API-001 | API root responds successfully |
| API-002 | Health endpoint returns backend status |
| API-003 | Database check succeeds |
| API-004 | Project creation works |
| API-005 | Project listing works |
| API-006 | Project retrieval works |
| API-007 | Project update works |
| API-008 | Active-job project deletion is rejected |
| API-009 | Invalid source URL is rejected |
| API-010 | Valid source metadata is retrieved |
| API-011 | Local video upload validates extensions |
| API-012 | Upload size limit is enforced |
| API-013 | Project settings validation works |
| API-014 | Transcription job can be started |
| API-015 | Generation job can be started |
| API-016 | Job progress can be retrieved |
| API-017 | Eligible download cancellation works |
| API-018 | Generated clip information is retrieved |
| API-019 | Generated video can be accessed |
| API-020 | Caption operations preserve original transcript |
| API-021 | Application settings can be updated |
| API-022 | Custom template restrictions are enforced |
| API-023 | Invalid project paths are rejected |
| API-024 | Queue and processing failures are reported |

These are specification-level test scenarios, not confirmation that every test is automated.

---

## 20. API Documentation and Maintenance

The API Reference should be updated whenever:

- A route is introduced or removed.
- An HTTP method changes.
- A request schema changes.
- A response structure changes.
- A validation rule changes.
- An endpoint becomes integrated with the frontend.
- Authentication or network configuration changes.

The active FastAPI route declarations and Pydantic schemas are the source of truth for exact endpoint paths and payload fields.

Future API documentation should include verified request and response examples.

---

## 21. Known API Limitations

1. Some frontend integrations are incomplete.
2. Caption-track operations are not fully integrated into the main frontend API helper.
3. Rendering-template operations are not fully integrated into the main frontend API helper.
4. Some routes are placeholders in the frontend.
5. Not every processing operation supports cancellation.
6. Processing progress granularity depends on backend reporting.
7. The processing queue currently uses one worker.
8. The API is designed for local single-user use, not public multi-user deployment.

---

**End of API Reference Document**

*DaniClip Studio — Local-first video clipping workspace.*