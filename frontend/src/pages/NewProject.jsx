
import { useState } from 'react'
import { NavLink } from 'react-router'
import {
  ArrowRight,
  Check,
  CheckCircle2,
  Clapperboard,
  Clock3,
  FileVideo,
  Film,
  HardDrive,
  Info,
  Link2,
  LoaderCircle,
  Plus,
  Scissors,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  X,
} from 'lucide-react'

import {
  getSourceMetadata,
  createProjectFromUrl,
  uploadLocalVideo,
  saveProjectGenerationSettings,
} from '../services/api'

import './NewProject.css'

const defaultSettings = {
  clip_duration: 'auto',
  number_of_clips: 'auto',
  video_format: '9:16',
  caption_language: 'english',
  viral_moment_style: 'balanced',
  generate_titles: true,
  generate_descriptions: true,
  generate_tags: true,
}

export default function NewProject() {
  const [sourceMode, setSourceMode] = useState('local')
  const [projectName, setProjectName] = useState('')
  const [description, setDescription] = useState('')
  const [videoFile, setVideoFile] = useState(null)
  const [sourceUrl, setSourceUrl] = useState('')
  const [metadata, setMetadata] = useState(null)
  const [settings, setSettings] = useState(defaultSettings)

  const [loading, setLoading] = useState(false)
  const [checkingUrl, setCheckingUrl] = useState(false)

  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [createdProject, setCreatedProject] = useState(null)

  function resetMessages() {
    setError('')
    setNotice('')
    setCreatedProject(null)
  }

  function updateSetting(key, value) {
    setSettings((current) => ({
      ...current,
      [key]: value,
    }))
  }

  function selectSourceMode(mode) {
    setSourceMode(mode)
    setError('')
    setNotice('')
    setMetadata(null)
  }

  async function checkUrl() {
    setError('')
    setNotice('')
    setMetadata(null)

    if (!sourceUrl.trim()) {
      setError('Please enter a video URL first.')
      return
    }

    setCheckingUrl(true)

    try {
      const result = await getSourceMetadata(sourceUrl.trim())
      const sourceMetadata = result?.metadata || result

      setMetadata(sourceMetadata)

      if (!projectName.trim() && sourceMetadata?.title) {
        setProjectName(sourceMetadata.title)
      }

      setNotice(
        'Source information retrieved successfully. Review it and create your project.'
      )
    } catch (err) {
      setError(err.message || 'Could not retrieve source information.')
    } finally {
      setCheckingUrl(false)
    }
  }

  async function createNewProject(event) {
    event.preventDefault()

    setError('')
    setNotice('')
    setCreatedProject(null)

    if (sourceMode === 'local' && !videoFile) {
      setError('Please select a video file to upload.')
      return
    }

    if (sourceMode === 'url' && !sourceUrl.trim()) {
      setError('Please enter a supported video URL.')
      return
    }

    if (sourceMode === 'local' && !projectName.trim()) {
      setError('Please enter a project name.')
      return
    }

    setLoading(true)

    try {
      let result

      if (sourceMode === 'local') {
        result = await uploadLocalVideo({
          projectName: projectName.trim(),
          description: description.trim(),
          videoFile,
        })
      } else {
        result = await createProjectFromUrl(sourceUrl.trim())
      }

      const project = result?.project || result

      if (!project?.id) {
        throw new Error(
          'Project was created, but the server did not return a project ID.'
        )
      }

      setCreatedProject(project)

      try {
        await saveProjectGenerationSettings(project.id, settings)

        setNotice(
          'Project and generation settings saved successfully.'
        )
      } catch (settingsError) {
        setNotice(
          `Project created successfully, but settings could not be saved: ${settingsError.message}`
        )
      }
    } catch (err) {
      setError(err.message || 'Could not create your project.')
    } finally {
      setLoading(false)
    }
  }

  function resetProjectForm() {
    setCreatedProject(null)
    setProjectName('')
    setDescription('')
    setVideoFile(null)
    setSourceUrl('')
    setMetadata(null)
    setSettings({ ...defaultSettings })
    setSourceMode('local')
    setError('')
    setNotice('')

    const fileInput = document.getElementById('project-video')
    if (fileInput) fileInput.value = ''
  }

  const metadataTitle = metadata?.title || metadata?.name
  const metadataDuration = metadata?.duration
  const metadataUploader =
    metadata?.uploader || metadata?.channel || metadata?.creator
  const metadataPlatform =
    metadata?.platform || metadata?.extractor_key

  const fileSize = videoFile
    ? `${(videoFile.size / (1024 * 1024)).toFixed(2)} MB`
    : ''

  return (
    <div className="new-project-page">

      <section className="np-heading">
        <div>
          <span className="np-eyebrow">
            <Sparkles size={14} />
            START SOMETHING NEW
          </span>

          <h1>
            New Project<span>.</span>
          </h1>

          <p>
            Bring your video into DaniClip Studio and prepare it for
            short-form content creation.
          </p>
        </div>

        <div className="np-heading-badge">
          <ShieldCheck size={16} />
          Local-first workspace
        </div>
      </section>

      {createdProject ? (
        <section className="np-success-panel">
          <div className="np-success-icon">
            <CheckCircle2 size={38} />
          </div>

          <span className="np-eyebrow">PROJECT CREATED</span>

          <h2>
            {createdProject.name || projectName || 'Your new project'}
          </h2>

          <p>
            Your project has been saved in the local workspace.
          </p>

          <div className="np-success-details">
            <div>
              <span>Project ID</span>
              <strong>{createdProject.id}</strong>
            </div>

            <div>
              <span>Source type</span>
              <strong>{createdProject.source_type || sourceMode}</strong>
            </div>

            <div>
              <span>Status</span>
              <strong>{createdProject.status || 'created'}</strong>
            </div>
          </div>

          {notice && (
            <div className="np-notice">
              <CheckCircle2 size={17} />
              {notice}
            </div>
          )}

          <div className="np-success-actions">
            <NavLink to="/projects" className="np-primary-button">
              View My Projects
              <ArrowRight size={17} />
            </NavLink>

            <button
              type="button"
              className="np-secondary-button"
              onClick={resetProjectForm}
            >
              <Plus size={17} />
              Create Another Project
            </button>
          </div>
        </section>
      ) : (
        <form
          className="np-layout"
          onSubmit={createNewProject}
        >
          <div className="np-main">

            {/* SOURCE SELECTION */}

            <section className="np-panel">
              <div className="np-panel-heading">
                <div className="np-step-number">01</div>

                <div>
                  <h2>Choose your video source</h2>
                  <p>
                    Select a video from your device or provide a source URL.
                  </p>
                </div>
              </div>

              <div className="np-source-options">

                <button
                  type="button"
                  className={`np-source-option ${sourceMode === 'local' ? 'active' : ''}`}
                  onClick={() => selectSourceMode('local')}
                >
                  <div className="np-source-icon">
                    <HardDrive size={22} />
                  </div>

                  <div>
                    <strong>Local Video</strong>
                    <span>Upload from this device</span>
                  </div>

                  <span className="np-radio-indicator">
                    {sourceMode === 'local' && <Check size={13} />}
                  </span>
                </button>

                <button
                  type="button"
                  className={`np-source-option ${sourceMode === 'url' ? 'active' : ''}`}
                  onClick={() => selectSourceMode('url')}
                >
                  <div className="np-source-icon">
                    <Link2 size={22} />
                  </div>

                  <div>
                    <strong>Video URL</strong>
                    <span>Use a supported source link</span>
                  </div>

                  <span className="np-radio-indicator">
                    {sourceMode === 'url' && <Check size={13} />}
                  </span>
                </button>

              </div>

              {sourceMode === 'local' ? (
                <div className="np-upload-wrapper">

                  <label
                    className={`np-dropzone ${videoFile ? 'has-file' : ''}`}
                    htmlFor="project-video"
                  >
                    {videoFile ? (
                      <>
                        <div className="np-upload-icon selected">
                          <FileVideo size={31} />
                        </div>

                        <strong className="np-selected-file-name">
                          {videoFile.name}
                        </strong>

                        <span>{fileSize} · Ready to upload</span>

                        <small>Choose another file by clicking here</small>
                      </>
                    ) : (
                      <>
                        <div className="np-upload-icon">
                          <UploadCloud size={34} />
                        </div>

                        <strong>Drop your video here</strong>

                        <span>
                          Or click to browse files on your device
                        </span>

                        <small>
                          MP4, MOV, MKV, WEBM, M4V or AVI · Maximum 5 GB
                        </small>
                      </>
                    )}
                  </label>

                  <input
                    id="project-video"
                    className="np-file-input"
                    type="file"
                    accept=".mp4,.mov,.mkv,.webm,.m4v,.avi,video/*"
                    onChange={(event) => {
                      const file = event.target.files?.[0] || null

                      setVideoFile(file)
                      resetMessages()

                      if (file && !projectName.trim()) {
                        setProjectName(
                          file.name.replace(/\.[^/.]+$/, '')
                        )
                      }
                    }}
                  />

                  {videoFile && (
                    <button
                      type="button"
                      className="np-remove-file"
                      onClick={() => {
                        setVideoFile(null)

                        const fileInput = document.getElementById('project-video')
                        if (fileInput) fileInput.value = ''
                      }}
                    >
                      <X size={15} />
                      Remove selected file
                    </button>
                  )}

                </div>
              ) : (
                <div className="np-url-section">

                  <label htmlFor="source-url">
                    Video source URL
                  </label>

                  <div className="np-url-input-row">
                    <div className="np-url-input-wrap">
                      <Link2 size={18} />

                      <input
                        id="source-url"
                        type="url"
                        placeholder="Paste your video URL here..."
                        value={sourceUrl}
                        onChange={(event) => {
                          setSourceUrl(event.target.value)
                          setMetadata(null)
                          resetMessages()
                        }}
                      />
                    </div>

                    <button
                      type="button"
                      className="np-check-button"
                      onClick={checkUrl}
                      disabled={checkingUrl || !sourceUrl.trim()}
                    >
                      {checkingUrl ? (
                        <LoaderCircle size={16} className="np-spin" />
                      ) : (
                        <CheckCircle2 size={16} />
                      )}

                      {checkingUrl ? 'Checking...' : 'Check URL'}
                    </button>
                  </div>

                  <p className="np-field-help">
                    Supported sources include YouTube, Twitch, Kick,
                    Facebook, Instagram and TikTok.
                  </p>

                  {metadata && (
                    <div className="np-metadata-card">
                      <div className="np-metadata-heading">
                        <CheckCircle2 size={19} />
                        <strong>Source information found</strong>
                      </div>

                      <div className="np-metadata-row">
                        <span>Title</span>
                        <strong>{metadataTitle || 'Not provided'}</strong>
                      </div>

                      {metadataUploader && (
                        <div className="np-metadata-row">
                          <span>Channel / Creator</span>
                          <strong>{metadataUploader}</strong>
                        </div>
                      )}

                      {metadataPlatform && (
                        <div className="np-metadata-row">
                          <span>Platform</span>
                          <strong>{metadataPlatform}</strong>
                        </div>
                      )}

                      {metadataDuration != null && (
                        <div className="np-metadata-row">
                          <span>Duration</span>
                          <strong>
                            {typeof metadataDuration === 'number'
                              ? `${Math.floor(metadataDuration / 60)}m ${Math.floor(metadataDuration % 60)}s`
                              : metadataDuration}
                          </strong>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="np-info-note">
                    <Info size={17} />
                    <span>
                      URL checking retrieves source information.
                      Actual video downloading is not available yet.
                    </span>
                  </div>

                </div>
              )}
            </section>

            {/* PROJECT INFORMATION */}

            <section className="np-panel">
              <div className="np-panel-heading">
                <div className="np-step-number">02</div>

                <div>
                  <h2>Project information</h2>
                  <p>
                    Give your project a name and optional description.
                  </p>
                </div>
              </div>

              <div className="np-form-field">
                <label htmlFor="project-name">Project name</label>

                <input
                  id="project-name"
                  type="text"
                  maxLength={200}
                  placeholder="e.g. My YouTube Highlights"
                  value={projectName}
                  onChange={(event) => setProjectName(event.target.value)}
                  required={sourceMode === 'local'}
                />

                <small>Maximum 200 characters</small>
              </div>

              <div className="np-form-field">
                <label htmlFor="project-description">
                  Description <span>OPTIONAL</span>
                </label>

                <textarea
                  id="project-description"
                  rows={3}
                  placeholder="What is this video project about?"
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                />
              </div>
            </section>

            {/* GENERATION SETTINGS */}

            <section className="np-panel">
              <div className="np-panel-heading">
                <div className="np-step-number">03</div>

                <div>
                  <h2>Clip generation settings</h2>
                  <p>
                    Configure your preferred output for this project.
                  </p>
                </div>
              </div>

              <div className="np-settings-grid">

                <div className="np-form-field">
                  <label htmlFor="clip-duration">
                    <Clock3 size={15} />
                    Clip duration
                  </label>

                  <select
                    id="clip-duration"
                    value={settings.clip_duration}
                    onChange={(event) =>
                      updateSetting('clip_duration', event.target.value)
                    }
                  >
                    <option value="auto">Automatic</option>
                    <option value="15-30">15–30 seconds</option>
                    <option value="30-60">30–60 seconds</option>
                    <option value="60-90">60–90 seconds</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="clip-count">
                    <Film size={15} />
                    Number of clips
                  </label>

                  <select
                    id="clip-count"
                    value={settings.number_of_clips}
                    onChange={(event) =>
                      updateSetting('number_of_clips', event.target.value)
                    }
                  >
                    <option value="auto">Automatic</option>
                    <option value="3">3 clips</option>
                    <option value="5">5 clips</option>
                    <option value="10">10 clips</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="video-format">
                    <Clapperboard size={15} />
                    Video format
                  </label>

                  <select
                    id="video-format"
                    value={settings.video_format}
                    onChange={(event) =>
                      updateSetting('video_format', event.target.value)
                    }
                  >
                    <option value="9:16">9:16 · Shorts / Reels</option>
                    <option value="16:9">16:9 · Landscape</option>
                    <option value="1:1">1:1 · Square</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="caption-language">
                    <Sparkles size={15} />
                    Caption language
                  </label>

                  <select
                    id="caption-language"
                    value={settings.caption_language}
                    onChange={(event) =>
                      updateSetting('caption_language', event.target.value)
                    }
                  >
                    <option value="english">English</option>
                  </select>

                  <small className="np-field-help">
                    English is supported in the first release.
                  </small>
                </div>

                <div className="np-form-field np-full-width">
                  <label htmlFor="viral-style">
                    <Scissors size={15} />
                    Clip style
                  </label>

                  <select
                    id="viral-style"
                    value={settings.viral_moment_style}
                    onChange={(event) =>
                      updateSetting('viral_moment_style', event.target.value)
                    }
                  >
                    <option value="balanced">Balanced</option>
                    <option value="high_engagement">High engagement</option>
                    <option value="funny">Funny</option>
                    <option value="educational">Educational</option>
                    <option value="gaming">Gaming</option>
                  </select>
                </div>

              </div>

              <div className="np-toggle-heading">
                <h3>Additional content</h3>
                <p>Choose what information should be prepared for your clips.</p>
              </div>

              <div className="np-checkbox-list">

                <label className="np-checkbox-option">
                  <input
                    type="checkbox"
                    checked={settings.generate_titles}
                    onChange={(event) =>
                      updateSetting('generate_titles', event.target.checked)
                    }
                  />

                  <span className="np-custom-check">
                    <Check size={13} />
                  </span>

                  <span className="np-checkbox-copy">
                    <strong>Generate titles</strong>
                    <small>Create suggested titles for clips</small>
                  </span>
                </label>

                <label className="np-checkbox-option">
                  <input
                    type="checkbox"
                    checked={settings.generate_descriptions}
                    onChange={(event) =>
                      updateSetting('generate_descriptions', event.target.checked)
                    }
                  />

                  <span className="np-custom-check">
                    <Check size={13} />
                  </span>

                  <span className="np-checkbox-copy">
                    <strong>Generate descriptions</strong>
                    <small>Create descriptions for clips</small>
                  </span>
                </label>

                <label className="np-checkbox-option">
                  <input
                    type="checkbox"
                    checked={settings.generate_tags}
                    onChange={(event) =>
                      updateSetting('generate_tags', event.target.checked)
                    }
                  />

                  <span className="np-custom-check">
                    <Check size={13} />
                  </span>

                  <span className="np-checkbox-copy">
                    <strong>Generate tags</strong>
                    <small>Suggest relevant video tags</small>
                  </span>
                </label>

              </div>
            </section>
          </div>

          {/* PROJECT SUMMARY */}

          <aside className="np-sidebar">
            <section className="np-summary-panel">

              <div className="np-summary-top-icon">
                <Sparkles size={21} />
              </div>

              <span className="np-eyebrow">PROJECT SUMMARY</span>

              <h2>Ready to create?</h2>

              <p>
                Review your source and settings before saving your project.
              </p>

              <div className="np-summary-divider" />

              <div className="np-summary-row">
                <span>Source</span>
                <strong>
                  {sourceMode === 'local' ? 'Local video' : 'Video URL'}
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Video</span>
                <strong className="np-summary-value">
                  {videoFile?.name ||
                    metadataTitle ||
                    (sourceMode === 'url' && sourceUrl
                      ? 'URL entered'
                      : 'Not selected')}
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Clip length</span>
                <strong>
                  {settings.clip_duration === 'auto'
                    ? 'Automatic'
                    : `${settings.clip_duration} sec`}
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Number of clips</span>
                <strong>
                  {settings.number_of_clips === 'auto'
                    ? 'Automatic'
                    : settings.number_of_clips}
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Format</span>
                <strong>{settings.video_format}</strong>
              </div>

              <div className="np-summary-row">
                <span>Captions</span>
                <strong>English</strong>
              </div>

              <div className="np-summary-note">
                <Info size={17} />
                <span>
                  Creating a project saves your source and settings.
                  Transcription and clip generation are separate processing steps.
                </span>
              </div>

              <button
                className="np-create-button"
                type="submit"
                disabled={loading || checkingUrl}
              >
                {loading ? (
                  <>
                    <LoaderCircle size={18} className="np-spin" />
                    Creating Project...
                  </>
                ) : (
                  <>
                    Create Project
                    <ArrowRight size={18} />
                  </>
                )}
              </button>

              <div className="np-privacy-note">
                <ShieldCheck size={14} />
                Saved in your local workspace
              </div>

            </section>
          </aside>
        </form>
      )}

      {error && (
        <div className="np-feedback np-feedback-error">
          <Info size={17} />
          {error}
        </div>
      )}

      {notice && !createdProject && (
        <div className="np-feedback np-feedback-success">
          <CheckCircle2 size={17} />
          {notice}
        </div>
      )}

    </div>
  )
}
