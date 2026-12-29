# User Interface Specification

## DaniClip Studio

| Document Property | Details |
|---|---|
| Document Type | User Interface Specification |
| Version | 1.0 |
| Status | Development |
| Related Documents | PRD, SRS, System Architecture, Component Design |
| Platform | Windows Desktop / Local Browser |
| Prepared By | M.Danish |
| Date | 29 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This document defines the user interface structure, navigation, visual design, screen responsibilities, interaction patterns, and usability requirements of DaniClip Studio.

It provides a reference for maintaining a consistent interface during development.

### 1.2 Design Goals

The interface should:

- Be simple for first-time users.
- Use a professional dark visual style.
- Keep common actions easy to find.
- Provide clear processing feedback.
- Avoid unnecessary navigation and clutter.
- Work locally through a desktop browser.
- Present errors in understandable language.
- Keep project creation and video processing straightforward.

### 1.3 Target Users

The interface is intended for:

- Content creators.
- YouTube and social media creators.
- Video editors.
- Users who want automated short-form video clips.
- Users with limited technical experience.

---

## 2. UI Technology

| Technology | Purpose |
|---|---|
| React | UI component development |
| React DOM | Browser rendering |
| React Router | Application navigation |
| Vite | Frontend development and build |
| Tailwind CSS | Styling utilities |
| Lucide React | Interface icons |
| CSS | Layout, visual effects, and custom styling |

The frontend communicates with the local FastAPI backend through the `/api` route.

---

## 3. Visual Design System

### 3.1 Overall Theme

DaniClip Studio uses a dark, premium desktop-workspace visual direction.

The interface should maintain:

- Dark purple and black surfaces.
- Clear visual hierarchy.
- Compact cards and panels.
- Consistent spacing.
- Subtle borders.
- Readable typography.
- Restrained accent colors.
- Consistent icon sizing.

### 3.2 Color Guidelines

| UI Element | Design Direction |
|---|---|
| Main background | Dark / near-black |
| Sidebar | Dark purple-black |
| Cards | Slightly lighter dark surfaces |
| Primary accent | Purple |
| Secondary accent | Orange |
| Primary text | White |
| Secondary text | Muted gray |
| Success | Green |
| Warning | Amber |
| Error | Red |
| Borders | Subtle dark-gray |

Exact colors should follow the active frontend CSS design tokens.

### 3.3 Typography

Typography should prioritize readability and consistency.

Guidelines:

- Use clear font hierarchy.
- Use medium or semibold weights for headings.
- Use regular weights for descriptions.
- Keep secondary text visually subdued.
- Avoid excessive font-size variation.
- Use consistent line spacing.

### 3.4 Layout Guidelines

The application should use:

- A persistent sidebar.
- A shared application header.
- A main content area.
- Reusable cards.
- Consistent page padding.
- Responsive content sizing.

Avoid unnecessary long scrolling, oversized empty sections, and duplicated information.

---

## 4. Application Navigation

### 4.1 Navigation Structure

The sidebar organizes application functionality into three groups.

**Workspace**
- Dashboard
- New Project
- Manual Video Editor

**Library**
- My Projects
- Clip Library
- Activity History
- Storage Manager

**Preferences**
- Settings
- Help & Support

### 4.2 Navigation Behaviour

Requirements:

- Each navigation item should have a clear label.
- The active route should be visually identifiable.
- Sidebar navigation should remain consistent between pages.
- Sidebar collapsed state should persist locally.
- Navigation should not require an online account.

### 4.3 Current Routes

| Route | Screen |
|---|---|
| `/` | Dashboard |
| `/projects` | My Projects |
| `/projects/:projectId` | Project Details |
| `/projects/:projectId/processing` | Processing Workspace |
| `/projects/:projectId/edit` | Edit Project placeholder |
| `/projects/:projectId/settings` | Generation Settings placeholder |
| `/new-project` | New Project |
| `/ai-viral-clips` | Redirect to New Project |
| `/editor` | Manual Video Editor |
| `/clip-library` | Clip Library |
| `/activity` | Activity History |
| `/storage` | Storage Manager |
| `/settings` | Settings |
| `/help` | Help & Support |

Unknown routes should display a fallback page rather than a broken interface.

---

## 5. Screen Specifications

### 5.1 Dashboard

**Component:** `pages/Dashboard.jsx`

Purpose:

Provide an overview of the application and quick access to important actions.

Expected UI responsibilities:

- Present the application overview.
- Provide access to project creation.
- Display relevant project information.
- Provide navigation to important workspace sections.

### 5.2 New Project

**Component:** `pages/NewProject.jsx`

Purpose:

Allow users to create a project from a local video or supported online video URL.

#### Source Selection

Two source types are supported:

1. Local Video.
2. Video URL.

#### Local Video Input

Supported extensions:

- MP4
- MOV
- MKV
- WEBM
- M4V
- AVI

The interface communicates a maximum upload size of 5 GB.

#### Video URL Input

Supported platform domains include:

- YouTube
- Twitch
- Kick
- Facebook
- Instagram
- TikTok

The interface should validate the URL and retrieve metadata before project creation where applicable.

#### Download Quality

Available options:

- 480p
- 720p
- 1080p

#### Project Information

Fields:

- Project name.
- Optional project description.

Project name supports a maximum length of 200 characters.

#### Generation Settings

| Setting | Available Values |
|---|---|
| Clip duration | 15–30, 30–60, 60–90 seconds |
| Number of clips | 3, 5, 10 |
| Video format | 9:16, 16:9, 1:1 |
| Caption language | English |
| Captions | Enabled / Disabled |
| Caption style | Pop / Box |

#### Additional Generation Options

- Generate titles.
- Generate descriptions.
- Generate tags.

#### Submission Behaviour

For local videos:

1. Validate selected file.
2. Upload source video.
3. Save generation settings.
4. Start transcription.
5. Open Processing Workspace.

For URL-based projects:

1. Validate source URL.
2. Retrieve metadata.
3. Create project.
4. Save generation settings.
5. Start download processing.
6. Continue into the processing workflow.

The UI must communicate validation and submission errors clearly.

### 5.3 Processing Workspace

**Component:** `pages/ProcessingWorkspace.jsx`

Purpose:

Display the current state of source acquisition, AI processing, and generated clips.

#### Main UI Sections

- Project information.
- Source video.
- Download progress.
- Transcription progress.
- Video analysis progress.
- Clip generation progress.
- Generated clips.
- Clip preview and editing controls.

#### Processing Stages

The interface should represent relevant stages such as:

1. Source preparation.
2. Audio extraction.
3. Audio chunking.
4. Speech recognition.
5. Visual analysis.
6. Transcript-visual fusion.
7. Highlight detection.
8. Clip rendering.
9. Completion.

Not every internal operation needs its own independent progress indicator if the backend does not expose that level of progress.

#### Progress Behaviour

- Refresh job information periodically.
- Display actual backend job status.
- Display progress where available.
- Show errors when a job fails.
- Avoid presenting a completed state before backend confirmation.
- Display generated clips when available.

The current workspace polls backend data approximately every 2.5 seconds.

### 5.4 My Projects

**Component:** `pages/MyProjects.jsx`

Purpose:

Present the user's saved projects.

Expected responsibilities:

- Retrieve project records.
- Display project names and status.
- Provide access to project details.
- Provide project navigation.
- Communicate empty and error states.

### 5.5 Project Details

**Component:** `pages/ProjectDetails.jsx`

Purpose:

Present information associated with an individual project.

The page should distinguish project information from processing status and generated clip information.

### 5.6 Clip Library

**Component:** `pages/ClipLibrary.jsx`

Purpose:

Provide a browsing interface for generated clips.

The interface should present relevant clip information and provide access to supported clip actions.

### 5.7 Activity History

**Component:** `pages/ActivityHistory.jsx`

Purpose:

Present available processing activity and job information.

The interface should make failed, completed, queued, and interrupted states understandable.

### 5.8 Storage Manager

**Component:** `pages/StorageManager.jsx`

Purpose:

Present information about local application storage.

It should distinguish:

- Project data.
- Source videos.
- Generated clips.
- Exports.
- Model files.
- Database backups.

Destructive storage operations require clear confirmation and must not silently remove user data.

### 5.9 Manual Video Editor

**Component:** `pages/ManualVideoEditor.jsx`

Purpose:

Provide the initial manual editing workspace interface.

Current UI elements include:

- Timeline.
- Video track.
- Caption track.
- Audio track.
- Tool selection.
- Zoom controls.
- Volume control.
- Preview controls.
- Inspector panel.

**Implementation status:** Prototype.

The current timeline uses demonstration content. Actual media editing, playback, splitting, export, undo, and redo are not fully implemented.

The interface must not imply that unavailable editing actions are functional.

### 5.10 Settings

**Component:** `pages/Settings.jsx`

Purpose:

Provide application-level configuration.

Settings should be local-first and clearly explain the effect of each available option.

The application does not require a user login or cloud account.

A separate light/dark theme selector is not part of the current intended settings interface.

### 5.11 Help & Support

**Component:** `pages/HelpSupport.jsx`

Purpose:

Help users understand application workflows and common problems.

Content should explain:

- Creating projects.
- Uploading videos.
- Using supported URLs.
- Processing stages.
- Generated clips.
- Local storage.
- Common errors.

---

## 6. Clip Preview and Editor Interface

**Component:** `components/ClipPlayerEditor.jsx`

Purpose:

Present a generated clip and expose available clip-level controls.

The interface should provide:

- Video preview.
- Clip information.
- Caption configuration where supported.
- Rendering configuration where supported.
- Save or update actions where implemented.
- Rerender functionality where available.

The interface should distinguish saved settings from unsaved changes.

---

## 7. Caption Style Interface

The current user-facing caption styles are Pop and Box.

### 7.1 Pop Style

Design characteristics:

- Poppins ExtraBold typography.
- White primary text.
- Orange highlight color `#FF7A00`.
- Black outline.
- No background panel.
- Pop animation.
- Bottom positioning by default.

### 7.2 Box Style

Design characteristics:

- Compact phrase panel.
- Black background.
- Readable text.
- Clear contrast.
- Consistent positioning.

### 7.3 Caption Configuration

The rendering configuration supports properties such as:

- Font family.
- Font size.
- Primary color.
- Highlight color.
- Outline.
- Shadow.
- Word grouping.
- Text positioning.
- Animation scale.

The UI should only expose settings that are supported by the active frontend and backend integration.

---

## 8. User Interaction Standards

### 8.1 Buttons

Buttons should:

- Use clear action labels.
- Indicate disabled states.
- Prevent accidental duplicate submissions.
- Show loading states during operations.
- Communicate success or failure.

### 8.2 Forms

Forms should:

- Clearly label fields.
- Validate required information.
- Display field-level errors.
- Preserve valid user input after recoverable errors.
- Avoid unnecessary complexity.

### 8.3 Loading States

Loading indicators should be used for:

- Backend requests.
- Project loading.
- Video uploads.
- Metadata retrieval.
- Processing operations.
- Clip retrieval.

### 8.4 Empty States

Empty states should explain:

- What information is missing.
- Why the section is empty.
- What action the user can take next.

### 8.5 Error States

Error messages should:

- Use understandable language.
- Explain the failed operation.
- Avoid exposing sensitive internal information.
- Provide a recovery action where possible.

---

## 9. Accessibility and Usability

The interface should follow these guidelines:

- Maintain readable text contrast.
- Use meaningful button labels.
- Provide accessible labels for form controls.
- Support keyboard navigation where practical.
- Avoid relying only on color to communicate status.
- Keep interactive controls visually distinguishable.
- Use consistent focus indicators.
- Provide understandable error feedback.

---

## 10. Local-First User Experience

DaniClip Studio is designed as a local-first application.

The interface should communicate:

- Processing runs through the local application backend.
- Project data is stored locally.
- SQLite is used for application records.
- The Parakeet ASR model runs locally.
- No user account is required.
- No cloud AI dependency is part of the current processing workflow.

The application interface should not imply that private project data is automatically uploaded to a cloud service.

---

## 11. Responsive Behaviour

The primary target is a Windows desktop browser.

Layout requirements:

- Maintain a stable sidebar and workspace layout.
- Adapt content panels to available browser width.
- Prevent horizontal overflow.
- Keep important actions accessible.
- Ensure cards and controls remain readable at smaller widths.

Mobile-specific optimization is not a primary current development target.

---

## 12. UI State and Data Consistency

The interface should use backend data as the source of truth for:

- Project status.
- Processing job status.
- Processing progress.
- Generated clip records.
- Saved project settings.

Temporary frontend state may be used for:

- Form inputs.
- Open panels.
- Selected tabs.
- Editor controls.
- Unsaved configuration.

A frontend-only state change must not be presented as a successful database operation.

---

## 13. Performance Guidelines

The interface should:

- Avoid unnecessary component re-rendering.
- Avoid excessive API polling.
- Use compact visual components.
- Load project data only when required.
- Avoid loading large video assets unnecessarily.
- Keep progress updates responsive.
- Handle slow local processing without freezing the interface.

---

## 14. UI Testing Requirements

| Test ID | Test Scenario |
|---|---|
| UI-001 | Application loads the Dashboard |
| UI-002 | Sidebar navigation works |
| UI-003 | Sidebar collapsed state persists |
| UI-004 | Local video selection validates file type |
| UI-005 | Upload size validation works |
| UI-006 | URL validation displays appropriate feedback |
| UI-007 | Project creation opens Processing Workspace |
| UI-008 | Processing progress reflects backend status |
| UI-009 | Generated clips are displayed |
| UI-010 | Clip preview loads successfully |
| UI-011 | Empty states are understandable |
| UI-012 | Error states are understandable |
| UI-013 | Unknown routes display a fallback page |
| UI-014 | Settings remain consistent after reload |
| UI-015 | Layout remains usable at supported desktop widths |

These are specification-level test cases, not a claim that all tests are already automated.

---

## 15. Known UI Limitations

1. Manual Video Editor is currently a prototype.
2. Project edit and generation settings routes are placeholders.
3. Some rendering-template capabilities are not integrated into the frontend.
4. Caption-track editing is not fully integrated into the main frontend API helper.
5. Some backend capabilities may not have a dedicated user interface.
6. Visual progress granularity depends on backend reporting.
7. Mobile-specific optimization is limited.

---

## 16. Future UI Improvements

Potential improvements include:

- Functional manual timeline editing.
- Better clip-level editing workflows.
- Integrated caption-track management.
- Integrated rendering-template management.
- Improved project organization.
- Better storage reporting.
- More detailed processing diagnostics.
- Additional accessibility improvements.
- Expanded responsive desktop layouts.

All future UI changes should maintain the local-first product direction.

---

## 17. Document Maintenance

This document should be updated when:

- Navigation structure changes.
- A new page is introduced.
- Existing UI components are redesigned.
- User workflows change.
- New controls become functional.
- Placeholder features are replaced.
- Frontend and backend integration changes.

The document should remain consistent with the PRD, SRS, Component Design Document, and System Architecture.

---

**End of User Interface Specification**

*DaniClip Studio — Local-first video clipping workspace.*