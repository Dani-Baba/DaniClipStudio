# Database Design Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Database Design Document |
| Version | 1.0 |
| Status | Development |
| Database Engine | SQLite |
| ORM | SQLModel / SQLAlchemy |
| Related Documents | SRS, System Architecture, Component Design |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document describes the database architecture and data organization of DaniClip Studio.

It defines:

- Database technology.
- Database location.
- Entity structure.
- Table responsibilities.
- Relationships.
- Data integrity.
- Indexing.
- Migration strategy.
- Backup and recovery.
- Data retention considerations.

### 1.2 Database Objectives

The database is designed to:

1. Store project information.
2. Track background processing jobs.
3. Store generated clip metadata.
4. Maintain original transcripts.
5. Store timestamped transcript words.
6. Support editable caption tracks.
7. Store project generation settings.
8. Store application configuration.
9. Maintain referential integrity.
10. Support reliable local backups.

---

## 2. Database Technology

| Component | Technology |
|---|---|
| Database | SQLite |
| ORM | SQLModel |
| SQL toolkit | SQLAlchemy |
| Database driver | Python SQLite |
| Foreign keys | Enabled |
| Database location | Local filesystem |
| Session management | SQLModel Session |

### 2.1 Database File

The primary database is stored at:

`DaniClip-Data/daniclip.db`

The database directory is created by the backend database initialization code.

### 2.2 Database Configuration

The database engine uses:

- SQLite connection.
- `check_same_thread=False`.
- SQL statement echo disabled.
- SQLite foreign-key enforcement enabled through a connection event.
- SQLModel sessions for database operations.

The application uses local database access rather than a remote database server.

---

## 3. Database Architecture

```text
DaniClip-Data/
|
+-- daniclip.db
|
+-- backups/
|   +-- automatic/
|
+-- projects/
    +-- {project_id}/
        +-- source/
        +-- audio/
        +-- chunks/
        +-- temporary/
        +-- clips/
        +-- exports/
        +-- analysis/
```

The SQLite database stores structured records and metadata.

Large media files, model files, analysis artifacts, and generated video files are maintained separately in local storage.

Database records may reference those filesystem resources through stored paths.

---

## 4. Database Entity Overview

The current application contains the following principal SQLModel entities.

| Entity | Table Responsibility |
|---|---|
| Project | Project and source information |
| ProcessingJob | Background job lifecycle |
| GeneratedClip | Generated clip metadata |
| ProjectGenerationSettings | Project-specific generation configuration |
| OriginalTranscript | Original speech recognition result |
| TranscriptWord | Word-level transcript timing |
| CaptionTrack | Editable caption information |
| AppSettings | Application configuration |

### 4.1 Logical Entity Relationships

```text
PROJECT
  |
  +---- PROCESSING_JOB
  |
  +---- PROJECT_GENERATION_SETTINGS
  |
  +---- ORIGINAL_TRANSCRIPT
  |         |
  |         +---- TRANSCRIPT_WORD
  |
  +---- CAPTION_TRACK
  |
  +---- GENERATED_CLIP
             |
             +---- PROCESSING_JOB (optional job reference)


APP_SETTINGS
  |
  +---- Application-wide configuration
```

This diagram represents logical relationships. It does not imply that every relationship has database-level cascading deletion configured.

---

## 5. Table Design

The following sections describe the current logical model fields. Exact SQL column types, nullability, defaults, and constraints are defined by the active SQLModel declarations and migrations.

### 5.1 Project Table

**Model:** `backend/app/models/project.py`

**Purpose:**

Stores the main project information and source video references.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `name` | Project name |
| `description` | Optional project description |
| `source_type` | Local or URL-based source type |
| `source_path` | Local source video path |
| `source_url` | Original source URL |
| `thumbnail_path` | Project thumbnail path |
| `status` | Project processing status |
| `created_at` | Creation timestamp |
| `updated_at` | Last update timestamp |

**Important design details:**

- Project name is indexed.
- Project status is indexed.
- Source and thumbnail paths refer to local resources.
- Project deletion is protected when active processing jobs exist.

### 5.2 ProcessingJob Table

**Model:** `backend/app/models/processing_job.py`

**Purpose:**

Tracks asynchronous application operations.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `project_id` | Foreign key to Project |
| `job_type` | Operation type |
| `status` | Job lifecycle status |
| `progress` | Processing progress |
| `total_clips` | Expected clip count |
| `completed_clips` | Completed clip count |
| `download_quality` | Requested download quality |
| `error_message` | Failure information |
| `created_at` | Job creation timestamp |
| `started_at` | Processing start timestamp |
| `completed_at` | Completion timestamp |
| `interrupted_at` | Interruption timestamp |

**Responsibilities:**

- Track queued jobs.
- Track active jobs.
- Track progress.
- Record successful completion.
- Record failures.
- Preserve interruption information.

The job record is used by the processing queue and frontend workspace.

### 5.3 GeneratedClip Table

**Model:** `backend/app/models/generated_clip.py`

**Purpose:**

Stores information about clips generated from project videos.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `project_id` | Foreign key to Project |
| `job_id` | Optional foreign key to ProcessingJob |
| `title` | Clip title |
| `file_path` | Generated video path |
| `description` | Clip description |
| `tags_json` | Serialized tags |
| `start_time` | Clip start position |
| `end_time` | Clip end position |
| `duration` | Clip duration |
| `captions_enabled` | Caption state |
| `caption_style` | Selected caption style |
| `layout_template` | Selected layout identifier |
| `video_format` | Output aspect ratio |
| `export_quality` | Requested export quality |
| `render_settings_json` | Serialized rendering configuration |
| `status` | Clip status |
| `created_at` | Creation timestamp |

The actual video file is stored on disk. The database stores its associated path and metadata.

### 5.4 ProjectGenerationSettings Table

**Model:** `backend/app/models/project_generation_settings.py`

**Purpose:**

Stores generation configuration associated with an individual project.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `project_id` | Unique foreign key to Project |
| `clip_duration` | Requested clip duration |
| `number_of_clips` | Requested clip count |
| `video_format` | Output aspect ratio |
| `caption_language` | Caption language |
| `captions_enabled` | Caption state |
| `caption_style` | Pop or Box style |
| `layout_template` | Layout selection |
| `render_config_json` | Rendering configuration |
| `export_quality` | Output quality setting |
| `viral_moment_style` | Legacy configuration field |
| `generate_titles` | Title generation option |
| `generate_descriptions` | Description generation option |
| `generate_tags` | Tag generation option |
| `created_at` | Creation timestamp |
| `updated_at` | Last update timestamp |

**Important constraints:**

- Each project has a unique associated generation settings record.
- Project reference uses a foreign key.
- Settings are validated through the project settings API.

### 5.5 OriginalTranscript Table

**Model:** `backend/app/models/original_transcript.py`

**Purpose:**

Stores the original transcript produced by local speech recognition.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `project_id` | Foreign key to Project |
| `job_id` | Optional foreign key to ProcessingJob |
| `language` | Transcript language |
| `engine` | ASR engine identifier |
| `model_name` | Recognition model name |
| `model_version` | Model version |
| `audio_duration` | Processed audio duration |
| `full_text` | Complete recognized transcript |
| `status` | Transcript processing status |
| `created_at` | Creation timestamp |

The current local ASR configuration uses Sherpa-ONNX with the Parakeet TDT 0.6B INT8 model.

The original transcript is maintained separately from editable caption data.

### 5.6 TranscriptWord Table

**Model:** `backend/app/models/transcript_word.py`

**Purpose:**

Stores individual recognized words and their timestamps.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `transcript_id` | Foreign key to OriginalTranscript |
| `word_index` | Word position |
| `word` | Recognized word |
| `start_time` | Word start timestamp |
| `end_time` | Word end timestamp |
| `is_uncertain` | Recognition uncertainty indicator |
| `uncertainty_reason` | Uncertainty explanation |
| `chunk_index` | Source audio chunk reference |

This table supports word-level timing and caption alignment.

### 5.7 CaptionTrack Table

**Model:** `backend/app/models/caption_track.py`

**Purpose:**

Stores editable caption tracks separately from the original transcript.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `project_id` | Foreign key to Project |
| `transcript_id` | Foreign key to OriginalTranscript |
| `language` | Caption language |
| `track_name` | Caption track name |
| `caption_data` | Serialized caption content |
| `style_data` | Serialized style configuration |
| `revision` | Current revision number |
| `created_at` | Creation timestamp |
| `updated_at` | Last update timestamp |

**Important design principle:**

Editing a caption track should not modify the immutable original transcript.

The revision field tracks changes to the caption track, but it is not a complete historical undo/version system.

### 5.8 AppSettings Table

**Model:** `backend/app/models/app_settings.py`

**Purpose:**

Stores application-level configuration values.

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `setting_key` | Unique setting identifier |
| `setting_value` | Stored setting value |
| `updated_at` | Last update timestamp |

**Constraints:**

- `setting_key` is unique.
- `setting_key` is indexed.
- Values are stored in the application settings representation.

Rendering-template storage also uses application settings for custom template configuration and default template selection.

---

## 6. Relationships and Referential Integrity

### 6.1 Project Relationships

A Project is the main parent entity.

Related records include:

- ProcessingJob.
- ProjectGenerationSettings.
- OriginalTranscript.
- GeneratedClip.
- CaptionTrack.

### 6.2 Transcript Relationships

An OriginalTranscript is associated with:

- A Project.
- An optional ProcessingJob.
- Multiple TranscriptWord records.
- CaptionTrack records.

### 6.3 Generated Clip Relationships

A GeneratedClip is associated with:

- A Project.
- An optional ProcessingJob.

### 6.4 Foreign-Key Enforcement

SQLite foreign-key enforcement is enabled when database connections are established.

Database operations must preserve valid references.

### 6.5 Deletion Behaviour

Project deletion is controlled through the project API.

The implementation:

1. Checks for active jobs.
2. Rejects deletion when active jobs exist.
3. Uses a controlled database transaction.
4. Handles project directory removal through quarantine.
5. Removes related records according to the implemented deletion logic.

The actual foreign-key `ON DELETE` behaviour should be checked in model declarations and migrations rather than assumed from the logical relationship diagram.

---

## 7. Indexing and Constraints

The current model definitions include important indexes and uniqueness constraints.

| Entity | Index / Constraint |
|---|---|
| Project | Indexed name |
| Project | Indexed status |
| ProjectGenerationSettings | Unique project reference |
| AppSettings | Unique setting key |
| AppSettings | Indexed setting key |
| Foreign-key fields | Relationship enforcement |

Additional indexing should be introduced only when supported by actual query patterns and measured performance.

### 7.1 Data Validation

Validation should cover:

- Project identifiers.
- Supported project settings.
- Job status transitions.
- Clip timing.
- Transcript word timestamps.
- Caption-track references.
- Configuration values.
- File path safety.

Application-level validation and database-level constraints serve different purposes and should complement each other.

---

## 8. Data Storage Strategy

### 8.1 Structured Data

Stored in SQLite:

- Projects.
- Processing jobs.
- Generation settings.
- Generated clip metadata.
- Original transcripts.
- Transcript words.
- Caption tracks.
- Application settings.

### 8.2 Filesystem Data

Stored outside the database:

- Source videos.
- Extracted audio.
- Audio chunks.
- Generated clips.
- Exported media.
- Project thumbnails.
- Visual analysis files.
- Transcript-visual fusion output.
- ASR model files.
- Database backups.

### 8.3 Storage Separation

Large binary media files are not stored directly inside SQLite records.

This keeps the database focused on structured information and references to local media resources.

---

## 9. Database Initialization

**File:** `backend/app/database.py`

The database initialization component:

1. Resolves the project root.
2. Creates the application data directory when required.
3. Configures the SQLite database URL.
4. Creates the database engine.
5. Enables SQLite foreign keys.
6. Provides session creation.

The application uses SQLModel sessions for database access.

---

## 10. Migration Strategy

Database schema changes are handled through application migration logic.

Relevant files include:

- `backend/app/main.py`
- `backend/app/migrations/`

The application startup process performs database safety and initialization operations.

### 10.1 Startup Order

The current startup sequence is:

1. Back up an existing database before migrations.
2. Create missing tables through SQLModel metadata.
3. Execute application migrations.
4. Create an initial backup for a new database where applicable.
5. Recover interrupted processing jobs.
6. Start the processing queue.
7. Start the automatic backup scheduler.

### 10.2 Current Migration Responsibilities

Existing migration logic includes:

- Adding `ProcessingJob.download_quality`.
- Adding `Project.thumbnail_path`.
- Migrating generation database structures.

### 10.3 Migration Safety

Future migrations should:

- Preserve existing project data.
- Avoid destructive schema changes without a backup.
- Support existing installations.
- Be tested against a copy of the database.
- Validate database integrity after migration.

---

## 11. Backup and Recovery

**Service:** `backend/app/services/backup_service.py`

### 11.1 Backup Method

The backup service uses SQLite's native backup API.

This is preferable to blindly copying an actively used database file.

### 11.2 Automatic Backup Policy

| Setting | Current Value |
|---|---|
| Backup interval | 24 hours |
| Maximum retained backups | 7 |
| Backup directory | `DaniClip-Data/backups/automatic` |
| Integrity verification | Enabled |
| Foreign-key verification | Enabled |

### 11.3 Backup Verification

The service checks:

- SQLite `PRAGMA integrity_check`.
- SQLite `PRAGMA foreign_key_check`.

### 11.4 Recovery Considerations

Recovery operations should preserve:

- Database consistency.
- Project records.
- Processing history.
- Existing source media.
- Generated clip files.
- User configuration.

A database backup does not automatically guarantee that every external media file is also backed up.

Project media and database backup policies should therefore be considered separately.

---

## 12. Transaction Management

Database transactions should be used for operations that modify related records.

Examples:

- Project creation.
- Project settings updates.
- Transcript persistence.
- Caption-track updates.
- Generated clip record creation.
- Project deletion.

### 12.1 Transaction Principles

- Commit only after successful operations.
- Roll back failed database operations.
- Avoid partial related-record updates.
- Validate foreign-key references.
- Keep filesystem and database changes coordinated.

Filesystem operations cannot automatically participate in a SQLite transaction. Operations involving both must use controlled temporary files, cleanup, and recovery logic.

---

## 13. Database Security

DaniClip Studio is designed for local single-user operation.

Database protection requirements include:

- Keep database files inside application data directories.
- Validate file paths before accessing project resources.
- Avoid exposing the database through public network interfaces.
- Avoid storing credentials or secrets in plain-text settings.
- Protect backups from accidental deletion.
- Avoid logging sensitive user content unnecessarily.

The application should continue to operate without requiring an online account.

---

## 14. Database Performance

Performance guidelines:

- Use indexes for frequently queried fields.
- Avoid unnecessary full-table queries.
- Retrieve project-related records using appropriate filters.
- Avoid storing large video files in database columns.
- Keep transactions reasonably short.
- Monitor database size.
- Avoid excessive writes during progress reporting.

SQLite is appropriate for the current local single-user application architecture.

A future database migration would require a separate architecture decision if multi-user or concurrent remote access becomes a requirement.

---

## 15. Database Testing Requirements

| Test ID | Test Scenario |
|---|---|
| DB-001 | Database file is created at the expected path |
| DB-002 | Required tables are initialized |
| DB-003 | Project records can be created |
| DB-004 | Project settings maintain unique project association |
| DB-005 | Processing jobs reference valid projects |
| DB-006 | Generated clips reference valid projects |
| DB-007 | Transcript words reference valid transcripts |
| DB-008 | Caption tracks preserve original transcripts |
| DB-009 | Unique application setting keys are enforced |
| DB-010 | Foreign-key enforcement works |
| DB-011 | Failed transactions roll back |
| DB-012 | Existing database migrations preserve data |
| DB-013 | Backup integrity check succeeds |
| DB-014 | Foreign-key check returns no errors |
| DB-015 | Interrupted jobs are recovered without deleting progress |

These are required verification scenarios, not a claim that all tests are automated.

---

## 16. Known Database Limitations

1. SQLite is intended for the current local single-user architecture.
2. Large media files are stored outside the database.
3. Caption-track revision tracking is not a complete undo/version history system.
4. Interrupted jobs are marked interrupted rather than automatically resumed.
5. Database backups do not automatically include all project media.
6. Filesystem and database operations require coordinated error handling.
7. Future schema changes must remain compatible with existing user installations.

---

## 17. Future Database Improvements

Potential improvements:

- More detailed migration version tracking.
- Expanded database integrity tests.
- Improved storage consistency checks.
- Caption revision history.
- More detailed job event history.
- Project archive and restore functionality.
- Backup and media recovery tooling.
- Query performance monitoring.

Future database changes must preserve existing user data.

---

## 18. Document Maintenance

This document should be updated whenever:

- A database model changes.
- A new table is introduced.
- A relationship changes.
- A migration is added.
- A database constraint changes.
- Backup policy changes.
- Data storage architecture changes.

All changes should be reflected in the System Architecture and Requirements Traceability Matrix where relevant.

---

**End of Database Design Document**

*DaniClip Studio — Local-first video clipping workspace.*