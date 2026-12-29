# Security and Privacy Document

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Security and Privacy |
| Version | 1.0 |
| Status | Development |
| Project | DaniClip Studio |
| Security Model | Local-first, Single-user |
| Backend | FastAPI |
| Database | SQLite |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document defines the security and privacy principles used in DaniClip Studio.

It describes how the application protects:

- User project data.
- Local video files.
- Generated clips.
- Transcripts.
- Application settings.
- Database records.
- Runtime dependencies.
- Local processing operations.

### 1.2 Security Objectives

The main security objectives are:

1. Keep user data under local control.
2. Prevent unauthorized network exposure.
3. Validate user-supplied input.
4. Protect local filesystem paths.
5. Preserve database integrity.
6. Reduce the risk of corrupted dependencies.
7. Prevent accidental loss of project data.
8. Minimize unnecessary external data transmission.
9. Provide safe failure handling.
10. Maintain transparent privacy behaviour.

---

## 2. Security Architecture

### 2.1 Local-first Design

DaniClip Studio is designed as a local-first desktop-style web application.

Its main components operate on the user's computer:

- React frontend.
- FastAPI backend.
- SQLite database.
- Local media storage.
- FFmpeg.
- Sherpa-ONNX.
- Parakeet TDT 0.6B INT8 speech recognition model.

The application does not require:

- User registration.
- Account login.
- A mandatory cloud database.
- A mandatory online AI service.

Cloud AI integration may be considered in a future roadmap, but it is not part of the current offline-first processing design.

### 2.2 Network Binding

The backend uses the local loopback address:

`127.0.0.1:8000`

This limits normal backend access to the local machine.

The frontend communicates with the backend through the `/api` route.

### 2.3 Security Boundary

Localhost binding is an important security measure, but it does not make the application immune to every local attack.

Other software running on the same computer may still be able to access local services.

Browser-based threats, malicious local software, compromised dependencies and unsafe user input must also be considered.

---

## 3. Data Privacy

### 3.1 Local Data Storage

Application data is stored locally.

Main data directory:

`DaniClip-Data`

Database:

`DaniClip-Data\daniclip.db`

The data directory contains application-managed information such as:

- Project records.
- Source video files.
- Generated clips.
- Thumbnails.
- Transcripts.
- Caption information.
- Automatic database backups.

### 3.2 Local AI Processing

Speech recognition uses:

**Parakeet TDT 0.6B INT8**

Runtime:

**Sherpa-ONNX**

The current speech recognition workflow is designed to run locally.

User video and audio are not intentionally sent to a cloud AI service for the current transcription workflow.

### 3.3 External Network Access

Local-first does not mean that every application operation works without internet access.

External network access may be required for:

- Source URL metadata retrieval.
- Video downloading.
- Runtime downloads during installation.
- Python dependency installation.
- Node.js dependency installation.
- FFmpeg downloads.
- ASR model downloads.
- Future application updates.

These operations should be distinguished from local media processing.

### 3.4 Data Minimization

The application should collect and store only information required for its functionality.

Unnecessary personal information should not be requested or retained.

### 3.5 User Data Ownership

Users should retain control over their local project files and database.

Application updates and reinstall procedures must avoid accidental deletion of the persistent data directory.

---

## 4. Authentication and Access Control

### 4.1 Current Authentication Model

DaniClip Studio is designed for local single-user operation.

The current application does not require account registration or login.

### 4.2 Access Control Limitations

There is no current multi-user authorization system.

The application should not be deployed as a public multi-user service without additional security controls.

### 4.3 Future Improvements

If multi-user or network access is introduced, the following controls should be considered:

- Authentication.
- Session management.
- Authorization.
- CSRF protection where applicable.
- Rate limiting.
- Secure credential storage.
- Audit logging.
- Network access restrictions.

---

## 5. API Security

### 5.1 Input Validation

All API inputs should be validated before processing.

Important validation areas:

- Project identifiers.
- Source URLs.
- Uploaded filenames.
- File extensions.
- Project settings.
- Rendering configuration.
- Caption data.
- Application settings.
- Processing job parameters.

### 5.2 HTTP Request Validation

The API should reject malformed or unsupported requests.

FastAPI and Pydantic validation are used for structured request handling.

### 5.3 Error Handling

Errors should not expose:

- Passwords.
- Private credentials.
- Sensitive local configuration.
- Unnecessary filesystem details.
- Internal secrets.

Error messages should provide enough information to diagnose application failures without unnecessarily exposing implementation details.

### 5.4 API Availability

The API is intended for local application communication.

Additional protections should be evaluated before supporting external network clients.

---

## 6. Source URL Security

The source metadata service validates external URLs before using yt-dlp.

### 6.1 Supported Platforms

The configured platform allowlist includes:

- YouTube.
- Twitch.
- Kick.
- Facebook.
- Instagram.
- TikTok.

### 6.2 URL Validation Rules

The source intake workflow should:

- Accept supported HTTP(S) URLs.
- Reject unsupported schemes.
- Reject embedded credentials.
- Reject unsupported custom ports.
- Reject unsupported domains.
- Reject playlist URLs where configured.
- Validate the hostname against the platform allowlist.

### 6.3 External Source Risks

External platforms may change their policies, URL structures, authentication requirements or download restrictions.

Source availability is not guaranteed.

The application should report source-specific failures without compromising local project data.

---

## 7. File and Filesystem Security

### 7.1 Upload Validation

Supported upload extensions include:

- MP4.
- MOV.
- MKV.
- WEBM.
- M4V.
- AVI.

Maximum configured upload size:

5 GB.

### 7.2 File Validation

File extensions alone cannot prove that a file is safe or valid.

The application should rely on appropriate media probing and processing checks before treating an uploaded file as valid media.

### 7.3 Path Traversal Protection

Media paths must be validated before filesystem access.

The backend should ensure that requested files remain inside their permitted project storage locations.

### 7.4 Temporary File Handling

Temporary upload and processing files should be handled safely.

Incomplete uploads should not be treated as completed source files.

Temporary files should be cleaned up where possible after failures.

### 7.5 Project Storage Isolation

Each project should use its own storage directory.

Media access should be associated with the correct project record and validated filesystem path.

---

## 8. Database Security

### 8.1 Database Technology

DaniClip Studio uses SQLite through SQLModel.

Database location:

`DaniClip-Data\daniclip.db`

### 8.2 Data Integrity

The database uses:

- Foreign key relationships.
- Database constraints.
- Controlled transaction handling.
- Application-level validation.

SQLite foreign key enforcement is enabled.

### 8.3 Database Initialization

The startup sequence includes:

1. Model registration.
2. Database table creation.
3. Migration execution.
4. Automatic backup.
5. Interrupted job recovery.
6. Processing queue initialization.
7. Automatic backup scheduler startup.

### 8.4 Migration Protection

A database backup is created before migrations to provide a recovery point.

Migration failures should be reported and handled safely.

### 8.5 Database Access

Database access should remain within the backend application workflow.

The application should not expose direct database operations to external clients.

---

## 9. Backup and Recovery Security

### 9.1 Automatic Backups

Automatic database backups are configured to run every 24 hours.

Backup directory:

`DaniClip-Data\backups\automatic`

Retention:

7 automatic backups.

### 9.2 Backup Integrity

Backup validation includes:

- SQLite integrity checks.
- Foreign key checks.
- Backup file verification.

### 9.3 Recovery

Backups provide a recovery option in case of database corruption or accidental changes.

A recovery procedure should verify the selected backup before replacing the active database.

### 9.4 Interrupted Processing

At startup, interrupted processing jobs are identified and marked as interrupted.

Existing progress information is preserved.

Automatic job continuation is not currently guaranteed.

---

## 10. Runtime and Dependency Security

### 10.1 Private Runtime

The installer uses application-managed runtime directories.

Expected runtime components include:

- Portable Python.
- Portable Node.js.
- FFmpeg.
- Backend dependencies.
- Frontend dependencies.
- Sherpa-ONNX model files.

The application runtime is intended to avoid unnecessary modifications to the system PATH.

### 10.2 Download Verification

The installer validates supported runtime downloads using SHA256 checksums where configured.

FFmpeg and model files also have validation steps.

### 10.3 Dependency Installation

Dependencies should be installed from their declared requirements and lock files.

The installer should report failed installations rather than silently continuing with incomplete dependencies.

### 10.4 Dependency Maintenance

Future maintenance should include:

- Dependency version reviews.
- Security vulnerability checks.
- Runtime updates.
- Removal of unused dependencies.
- Verification of downloaded packages.

---

## 11. Media Processing Security

### 11.1 FFmpeg

FFmpeg processes user-provided and downloaded media.

Media processing should be performed through controlled application services.

### 11.2 External Media Risks

Video and audio files may be malformed or unusually large.

The application should handle media probing and rendering failures without corrupting unrelated project data.

### 11.3 Resource Management

Processing operations should account for:

- Available RAM.
- CPU usage.
- Disk space.
- Temporary file growth.
- Processing duration.

The current queue uses one worker to limit concurrent processing demand.

---

## 12. Logging and Monitoring

### 12.1 Logging Objectives

Logs should help diagnose:

- Application startup failures.
- API errors.
- Download failures.
- Transcription failures.
- Rendering failures.
- Database issues.
- Installer errors.

### 12.2 Sensitive Information

Logs should avoid unnecessary exposure of:

- User credentials.
- Authentication tokens.
- Private URLs containing secrets.
- Sensitive personal data.
- Unnecessary absolute filesystem details.

### 12.3 Error Monitoring

Important failures should be associated with the relevant project or processing job where possible.

---

## 13. Security Risks and Mitigation

| Risk | Potential Impact | Mitigation |
|---|---|---|
| Malicious source URL | Unsafe network request | URL allowlist and validation |
| Invalid media file | Processing failure | Media validation and controlled errors |
| Path traversal | Unauthorized file access | Path validation |
| Database corruption | Data loss | Automatic backups and integrity checks |
| Interrupted upload | Incomplete project data | Temporary file handling |
| Corrupted runtime download | Installation failure | Checksum validation |
| Excessive media processing | Resource exhaustion | Single-worker queue and file limits |
| Dependency vulnerability | Application compromise | Dependency maintenance |
| Local malicious software | Local data exposure | OS-level security and restricted network binding |
| Public network exposure | Unauthorized API access | Loopback binding and deployment restrictions |

---

## 14. Security Limitations

The following limitations must be understood:

1. The application currently has no account authentication.
2. The application is designed for local single-user use.
3. Localhost binding does not protect against all local malicious software.
4. SQLite database files are stored on the local filesystem.
5. Local files depend partly on the security of the user's Windows account.
6. External source downloading requires network access.
7. Third-party dependencies may contain vulnerabilities.
8. The application does not currently provide a complete security audit system.
9. Public multi-user deployment is outside the current security design.
10. Cloud AI privacy controls are not part of the current implementation.

---

## 15. Recommended Security Improvements

Future improvements should include:

- Automated dependency vulnerability scanning.
- Additional upload content validation.
- Stronger media processing resource limits.
- More comprehensive filesystem permission checks.
- Structured security event logging.
- Backup restoration testing.
- API security regression tests.
- Installer signature verification.
- Security review before network-accessible deployment.
- Documented incident recovery procedures.

---

## 16. Security Verification Checklist

| ID | Security Requirement | Verification |
|---|---|---|
| SEC-001 | Backend binds to localhost | Inspect runtime configuration |
| SEC-002 | Source URLs are validated | Test invalid URLs |
| SEC-003 | Upload extensions are restricted | Test unsupported files |
| SEC-004 | Upload size is limited | Test oversized upload |
| SEC-005 | Path traversal is prevented | Test invalid paths |
| SEC-006 | SQLite integrity is maintained | Run integrity check |
| SEC-007 | Foreign key enforcement is enabled | Run foreign key check |
| SEC-008 | Automatic backups are created | Inspect backup directory |
| SEC-009 | Runtime downloads are verified | Inspect installer logs |
| SEC-010 | Local transcription is used | Inspect processing configuration |
| SEC-011 | Existing user data is preserved | Test reinstall |
| SEC-012 | Errors avoid sensitive disclosure | Review error responses and logs |

---

## 17. Privacy Commitment

DaniClip Studio is designed around local ownership and local processing.

The current architecture aims to keep project information, uploaded media, generated clips, transcripts and application database records on the user's computer.

Internet access is used where necessary for external source intake, downloads, installation and dependency retrieval.

Future cloud integrations must introduce clear user consent, transparent data handling and appropriate security controls before processing user content remotely.

---

**End of Security and Privacy Document**

*DaniClip Studio — Local-first video clipping workspace.*