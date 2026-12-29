# Requirements Traceability Matrix (RTM)

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | Requirements Traceability Matrix |
| Version | 1.0 |
| Status | Development |
| Related Documents | PRD 1.0, SRS 1.0 |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Purpose

This document establishes traceability between product requirements, software requirements, implementation components, and verification scenarios for DaniClip Studio.

It helps ensure that:

- Product requirements are represented in the SRS.
- Software requirements have identifiable implementation locations.
- Requirements can be verified through test cases.
- Incomplete features remain visible.
- Future changes can be assessed systematically.

## 2. Traceability Structure

Each requirement should be traceable through the following chain:

**PRD Requirement → SRS Requirement → Implementation Component → Test Case → Verification Status**

The implementation and test mappings in this document identify known source locations and planned verification scenarios. They do not claim that every test has already been executed.

## 3. Requirement Status Definitions

| Status | Meaning |
|---|---|
| Implemented | Relevant functionality exists in the current source code |
| Partially Implemented | Some functionality exists, but integration or capability is incomplete |
| Prototype | Interface or demonstration exists without full operational behaviour |
| Planned | Not implemented as a completed feature |
| Not Verified | Implementation exists, but formal verification evidence is not recorded |

## 4. Product-to-Software Requirement Mapping

| PRD ID | Product Requirement | SRS IDs |
|---|---|---|
| FR-01 | Source video intake | FR-SRC-001 to FR-SRC-005 |
| FR-02 | Local video upload | FR-SRC-001 to FR-SRC-003 |
| FR-03 | URL metadata retrieval | FR-SRC-004 to FR-SRC-007 |
| FR-04 | Source downloading | FR-SRC-008 to FR-SRC-010 |
| FR-05 | Project management | FR-PRJ-001 to FR-PRJ-008 |
| FR-06 | Project generation settings | FR-SET-001 to FR-SET-009 |
| FR-07 | Audio extraction | FR-AUD-001 to FR-AUD-004 |
| FR-08 | Audio chunking | FR-AUD-005 to FR-AUD-007 |
| FR-09 | Speech recognition | FR-ASR-001 to FR-ASR-005 |
| FR-10 | Transcript storage | FR-ASR-006 to FR-ASR-009 |
| FR-11 | Visual analysis | FR-VIS-001 to FR-VIS-006 |
| FR-12 | Transcript-visual fusion | FR-HL-001 to FR-HL-002 |
| FR-13 | Highlight detection | FR-HL-003 to FR-HL-009 |
| FR-14 | Automatic clip generation | FR-REN-001 to FR-REN-006 |
| FR-15 | Caption rendering | FR-REN-007 to FR-REN-008 |
| FR-16 | Video rendering | FR-REN-003 to FR-REN-006 |
| FR-17 | Generated clip management | FR-REN-009 to FR-REN-011 |
| FR-18 | Processing job management | FR-JOB-001 to FR-JOB-010 |
| FR-19 | Processing recovery | FR-JOB-007 to FR-JOB-009 |
| FR-20 | Application settings | FR-APP-001 to FR-APP-003 |
| FR-21 | Rendering templates | FR-TPL-001 to FR-TPL-006 |
| FR-22 | Local data storage | FR-DAT-001 to FR-DAT-002 |
| FR-23 | Database backup | FR-DAT-003 to FR-DAT-007 |
| FR-24 | Application installation | Deployment requirements in Sections 5 and 7 |
| FR-25 | Application launch | System requirements SYS-01 to SYS-04 |

## 5. Software Requirement to Implementation Mapping

### 5.1 Source Intake and Project Management

| SRS IDs | Implementation Location | Status |
|---|---|---|
| FR-SRC-001 to FR-SRC-003 | `backend/app/routers/local_upload.py` | Implemented |
| FR-SRC-004 to FR-SRC-007 | `backend/app/routers/source_intake.py`, `backend/app/services/source_metadata_service.py` | Implemented |
| FR-SRC-008 to FR-SRC-010 | `backend/app/services/source_download_service.py`, `backend/app/routers/processing_jobs.py` | Implemented |
| FR-PRJ-001 to FR-PRJ-008 | `backend/app/routers/projects.py` | Implemented |

### 5.2 Settings and Media Analysis

| SRS IDs | Implementation Location | Status |
|---|---|---|
| FR-SET-001 to FR-SET-009 | `backend/app/routers/project_settings.py`, `backend/app/models/project_generation_settings.py` | Implemented |
| FR-AUD-001 to FR-AUD-004 | `backend/app/services/audio_extraction_service.py` | Implemented |
| FR-AUD-005 to FR-AUD-007 | `backend/app/services/audio_chunking_service.py` | Implemented |
| FR-AUD-008 | `backend/app/services/audio_extraction_service.py` | Implemented |
| FR-ASR-001 to FR-ASR-005 | `backend/app/services/asr_inference_service.py` | Implemented |
| FR-ASR-006 to FR-ASR-009 | `backend/app/services/transcript_service.py`, `backend/app/models/original_transcript.py`, `backend/app/models/transcript_word.py` | Implemented |
| FR-VIS-001 to FR-VIS-006 | `backend/app/services/visual_analysis_service.py` | Implemented |

### 5.3 Highlight Detection and Rendering

| SRS IDs | Implementation Location | Status |
|---|---|---|
| FR-HL-001 to FR-HL-002 | `backend/app/services/transcript_visual_fusion_service.py` | Implemented |
| FR-HL-003 to FR-HL-009 | `backend/app/services/viral_moment_detection_service.py` | Implemented |
| FR-REN-001 to FR-REN-008 | `backend/app/services/generation_render_service.py`, `backend/app/services/caption_render_service.py` | Implemented |
| FR-REN-009 to FR-REN-011 | `backend/app/services/generation_render_service.py`, `backend/app/routers/processing_jobs.py` | Implemented |

**Implementation qualification:** The generation renderer currently normalizes the active layout to Blur Background. Additional layout configurations and template definitions do not mean that every layout is operational.

### 5.4 Caption Tracks and Background Jobs

| SRS IDs | Implementation Location | Status |
|---|---|---|
| FR-CAP-001 to FR-CAP-003 | `backend/app/models/original_transcript.py`, `backend/app/models/caption_track.py`, `backend/app/services/caption_track_service.py` | Implemented |
| FR-CAP-004 to FR-CAP-006 | `backend/app/services/caption_track_service.py`, `backend/app/routers/captions.py` | Backend implemented; frontend integration incomplete |
| FR-JOB-001 to FR-JOB-010 | `backend/app/routers/processing_jobs.py`, `backend/app/services/processing_queue_service.py`, `backend/app/services/recovery_service.py` | Implemented |

### 5.5 Application Settings, Templates, and Data

| SRS IDs | Implementation Location | Status |
|---|---|---|
| FR-APP-001 to FR-APP-003 | `backend/app/routers/app_settings.py` | Implemented |
| FR-TPL-001 to FR-TPL-006 | `backend/app/routers/render_templates.py`, `backend/app/services/render_template_storage_service.py` | Backend implemented; frontend integration incomplete |
| FR-DAT-001 to FR-DAT-002 | `backend/app/database.py`, `backend/app/services/storage_service.py` | Implemented |
| FR-DAT-003 to FR-DAT-007 | `backend/app/services/backup_service.py`, `backend/app/main.py` | Implemented |
| FR-DAT-008 | `scripts/setup/install.ps1` | Implemented in installer workflow; reinstall verification required |

### 5.6 Frontend and Installation

| Requirement | Implementation Location | Status |
|---|---|---|
| Browser-based application | `frontend/src/App.jsx` | Implemented |
| Frontend API communication | `frontend/src/services/api.js` | Implemented |
| New project workflow | `frontend/src/pages/NewProject.jsx` | Implemented |
| Processing workspace | `frontend/src/pages/ProcessingWorkspace.jsx` | Implemented |
| Project listing | `frontend/src/pages/MyProjects.jsx` | Implemented |
| Clip library | `frontend/src/pages/ClipLibrary.jsx` | Implemented |
| Manual editor | `frontend/src/pages/ManualVideoEditor.jsx` | Prototype |
| Project edit route | `frontend/src/App.jsx` | Placeholder |
| Generation settings route | `frontend/src/App.jsx` | Placeholder |
| Installer | `setup.bat`, `scripts/setup/install.ps1` | Implemented |
| Application launcher | `scripts/start.bat` | Implemented |

## 6. Requirement-to-Test Traceability

The following table maps requirements to verification scenarios defined in the SRS.

| SRS Requirement Group | Test Cases | Verification Method |
|---|---|---|
| Source intake | TC-001 to TC-004 | Integration / API |
| Audio processing | TC-005 | Integration |
| Speech recognition | TC-006 | Integration |
| Visual analysis | TC-007 | Integration |
| Transcript-visual fusion | TC-008 | Integration |
| Clip generation | TC-009 | End-to-end |
| Caption rendering | TC-010, TC-011 | Media inspection |
| Job recovery | TC-012 | Integration |
| Database backup | TC-013 | Database integrity |
| Project deletion | TC-014 | API / Integration |
| Installer data preservation | TC-015 | Fresh-install / Reinstall |

## 7. Non-Functional Requirement Traceability

| NFR | Requirement | Implementation / Evidence |
|---|---|---|
| NFR-01 | Local operation | FastAPI loopback binding and local services |
| NFR-02 | Privacy | Local database, media storage, and local ASR |
| NFR-03 | Reliability | Job status handling and failure cleanup |
| NFR-04 | Data integrity | SQLite backup verification and foreign-key checks |
| NFR-05 | Maintainability | Separated frontend, backend, models, and services |
| NFR-06 | Usability | Frontend status and processing workflows |
| NFR-07 | Installation | Portable runtime installer |
| NFR-08 | Portability | Installer root path detection |
| NFR-09 | Storage preservation | Installer data directory handling |
| NFR-10 | Processing validation | Source, model, manifest, and path validation |
| NFR-11 | Single-user operation | Local application architecture |
| NFR-12 | Performance | Chunked audio processing and background job queue |

## 8. Verification Status

The following status describes the current documentation and known implementation evidence.

| Area | Implementation Status | Verification Status |
|---|---|---|
| Source intake | Implemented | Not fully documented |
| Project management | Implemented | Not fully documented |
| Audio processing | Implemented | Not fully documented |
| Speech recognition | Implemented | Not fully documented |
| Visual analysis | Implemented | Not fully documented |
| Highlight detection | Implemented | Not fully documented |
| Clip generation | Implemented | Not fully documented |
| Caption rendering | Implemented | Not fully documented |
| Processing queue | Implemented | Not fully documented |
| Backup and recovery | Implemented | Not fully documented |
| Manual video editor | Prototype | Not verified as functional editor |
| Rendering layouts | Partial | Only Blur Background confirmed active |
| Caption track frontend integration | Incomplete | Not verified |
| Rendering template frontend integration | Incomplete | Not verified |
| Automated regression suite | Incomplete | No established automated suite |

A feature being present in source code does not automatically mean that all acceptance criteria have passed.

## 9. Change Impact Analysis

When a requirement changes, review the following:

1. PRD requirement and product scope.
2. Related SRS requirement IDs.
3. Backend router and service dependencies.
4. Database models and migrations.
5. Frontend API and UI dependencies.
6. Related test cases.
7. Installer and data compatibility.
8. User documentation.

Database schema changes must be reviewed for migration and backup requirements.

API changes must be reviewed for compatibility with existing frontend operations.

## 10. Traceability Maintenance Rules

- Every new functional requirement should receive a unique ID.
- Existing requirement IDs should not be reused.
- Removed requirements should be marked as retired rather than silently deleted.
- Implementation paths should be updated when files are moved or renamed.
- Test references should be updated when test cases change.
- Implemented status should not be confused with verified status.
- Planned features should not be marked implemented before their functionality exists.

## 11. Known Limitations

1. The RTM maps known source files but does not contain line-level references.
2. Test case identifiers are currently defined at a high level.
3. Automated test execution evidence is not yet maintained here.
4. Some frontend integrations remain incomplete.
5. Some rendering capabilities exist only as configuration or template definitions.
6. The matrix requires updates whenever architecture or requirements change.

---

**End of Requirements Traceability Matrix**

*DaniClip Studio — Local-first video clipping workspace.*