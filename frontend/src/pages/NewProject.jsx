
import { useEffect, useState } from 'react'
import { NavLink, useNavigate } from 'react-router'
import {
  ArrowRight, Check, CheckCircle2, Clapperboard, Clock3,
  FileVideo, Film, HardDrive, Info, Link2, LoaderCircle,
  Plus, ShieldCheck, Sparkles, UploadCloud, X,
  Download, Ban, RefreshCw,
} from 'lucide-react'

import {
  getSourceMetadata,
  createProjectFromUrl,
  uploadLocalVideo,
  saveProjectGenerationSettings,
  startProjectTranscription,
  getProcessingJobs,
  cancelProcessingJob,
} from '../services/api'

import './NewProject.css'

const defaultSettings = {
  clip_duration: '15-30',
  number_of_clips: '3',
  video_format: '9:16',
  caption_language: 'english',
  captions_enabled: true,
  caption_style: 'default',
  layout_template: 'blur_background',
  export_quality: '1080p',
  generate_titles: true,
  generate_descriptions: true,
  generate_tags: true,
}

const defaultCaptionConfig = {
  enabled: true,
  animation: 'pop',
  font: 'Poppins ExtraBold',
  font_size: 72,
  primary_color: '#FFFFFF',
  highlight_color: '#FF7A00',
  key_color: '#FFFFFF',
  outline_width: 3,
  outline_color: '#000000',
  shadow_enabled: true,
  shadow_strength: 2,
  words_per_group: 4,
  uppercase: true,
  pop_scale: 112,
  position: 'bottom',
  background_enabled: false,
  background_preset: 'solid_black',
  background_color: '#000000',
  background_opacity: 100,
  border_enabled: false,
  border_color: '#000000',
  border_width: 0,
  corner_radius: 24,
  glow_enabled: false,
  glow_color: '#000000',
  glow_strength: 0,
}

const captionAnimationOptions = [
  {
    value: 'pop',
    label: 'Pop',
    description: 'Word-by-word animated captions',
  },
  {
    value: 'box',
    label: 'Box',
    description: 'Black panel with multicolor animated words',
  },
]

const activeStatuses = ['queued', 'processing', 'cancelling']

function normalizeCaptionConfig(config) {
  const animation = config?.animation === 'box' ? 'box' : 'pop'

  return {
    ...defaultCaptionConfig,
    ...config,
    animation,
    background_enabled: animation === 'box',
    background_preset: 'solid_black',
    background_color: '#000000',
    background_opacity: 100,
    border_enabled: false,
    border_color: '#000000',
    border_width: 0,
    glow_enabled: false,
    glow_color: '#000000',
    glow_strength: 0,
  }
}

function formatDuration(value) {
  if (typeof value !== 'number') return value || 'Not provided'
  return `${Math.floor(value / 60)}m ${Math.floor(value % 60)}s`
}

function StatusLabel({ status }) {
  const labels = {
    queued: 'Waiting in queue',
    processing: 'Processing',
    cancelling: 'Cancelling',
    completed: 'Completed',
    failed: 'Failed',
    interrupted: 'Interrupted',
    cancelled: 'Cancelled',
  }

  return (
    <strong className={`np-job-status status-${status || 'unknown'}`}>
      {labels[status] || status || 'Unknown'}
    </strong>
  )
}

function ProgressPanel({ job, title, description, icon }) {
  const hasRealProgress =
    job?.progress !== undefined &&
    job?.progress !== null &&
    Number.isFinite(Number(job.progress))

  const progress = hasRealProgress
    ? Math.min(100, Math.max(0, Number(job.progress)))
    : 0

  return (
    <section className="np-processing-panel">
      <div className="np-processing-heading">
        {icon}
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
        {job ? (
          <StatusLabel status={job.status} />
        ) : (
          <span className="np-job-status status-queued">Preparing</span>
        )}
      </div>

      {job && (
        <>
          <div className="np-progress-track">
            <div
              className="np-progress-fill"
              style={{ width: `${progress}%` }}
            />
          </div>

          <div className="np-progress-meta">
            <strong>{hasRealProgress ? `${progress}%` : 'Processing'}</strong>
            <span>Job #{job.id}</span>
          </div>

          {job.error_message && (
            <p className="np-job-error">{job.error_message}</p>
          )}
        </>
      )}

      {!job && (
        <p className="np-field-help">
          Waiting for the background queue...
        </p>
      )}
    </section>
  )
}

export default function NewProject() {
  const navigate = useNavigate()

  const [sourceMode, setSourceMode] = useState('local')
  const [projectName, setProjectName] = useState('')
  const [description, setDescription] = useState('')
  const [videoFile, setVideoFile] = useState(null)
  const [sourceUrl, setSourceUrl] = useState('')
  const [metadata, setMetadata] = useState(null)
  const [downloadQuality, setDownloadQuality] = useState('1080p')
  const [settings, setSettings] = useState({ ...defaultSettings })
  const [captionConfig, setCaptionConfig] = useState({
    ...defaultCaptionConfig,
  })

  const [loading, setLoading] = useState(false)
  const [checkingUrl, setCheckingUrl] = useState(false)
  const [cancelling, setCancelling] = useState(false)

  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [createdProject, setCreatedProject] = useState(null)
  const [downloadJob, setDownloadJob] = useState(null)
  const [transcriptionJob, setTranscriptionJob] = useState(null)
  const [trackingError, setTrackingError] = useState('')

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

  function updateCaptionConfig(key, value) {
    setCaptionConfig((current) =>
      normalizeCaptionConfig({
        ...current,
        [key]: value,
      })
    )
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
        'Source information retrieved successfully. Review it before generating clips.'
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
    setDownloadJob(null)
    setTranscriptionJob(null)
    setTrackingError('')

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

    if (
      sourceMode === 'url' &&
      !['480p', '720p', '1080p'].includes(downloadQuality)
    ) {
      setError('Please select a valid download quality.')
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
        result = await createProjectFromUrl(
          sourceUrl.trim(),
          downloadQuality
        )
      }

      const project = result?.project || result

      if (!project?.id) {
        throw new Error(
          'Project was created, but the server did not return a project ID.'
        )
      }

      const generationSettings = {
        ...settings,
        layout_template: 'blur_background',
        caption_style: 'default',
        render_config: {
          captions: {
            ...normalizeCaptionConfig(captionConfig),
            enabled: settings.captions_enabled,
          },
        },
      }

      try {
        await saveProjectGenerationSettings(
          project.id,
          generationSettings
        )
      } catch (settingsError) {
        throw new Error(
          `Project was created, but generation settings could not be saved: ${settingsError.message}`,
          { cause: settingsError }
        )
      }

      if (result?.download_job) {
        setDownloadJob(result.download_job)
      }

      if (sourceMode === 'local') {
        try {
          const job = await startProjectTranscription(project.id)
          setTranscriptionJob(job)
        } catch (transcriptionError) {
          throw new Error(
            `Project and settings were saved, but video analysis could not start: ${transcriptionError.message}`,
            { cause: transcriptionError }
          )
        }
      }

      navigate(`/projects/${project.id}/processing`)
    } catch (err) {
      setError(err.message || 'Could not start your project.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!createdProject?.id) return

    let mounted = true
    let requestInProgress = false

    async function refreshJobs() {
      if (requestInProgress) return
      requestInProgress = true

      try {
        const result = await getProcessingJobs()
        if (!mounted) return

        const jobs = Array.isArray(result)
          ? result
          : result?.items || result?.jobs || []

        const projectJobs = jobs
          .filter(
            (job) =>
              Number(job.project_id) === Number(createdProject.id)
          )
          .sort((a, b) => b.id - a.id)

        const latestDownload = projectJobs.find(
          (job) => job.job_type === 'download'
        )

        const latestTranscription = projectJobs.find(
          (job) => job.job_type === 'transcription'
        )

        if (latestDownload) setDownloadJob(latestDownload)
        if (latestTranscription) setTranscriptionJob(latestTranscription)

        setTrackingError('')
      } catch (err) {
        if (mounted) {
          setTrackingError(
            err.message || 'Could not refresh processing status.'
          )
        }
      } finally {
        requestInProgress = false
      }
    }

    refreshJobs()

    const intervalId = window.setInterval(refreshJobs, 2000)

    return () => {
      mounted = false
      window.clearInterval(intervalId)
    }
  }, [createdProject?.id])

  async function handleCancelDownload() {
    if (!downloadJob?.id || cancelling) return

    setCancelling(true)
    setError('')

    try {
      const updatedJob = await cancelProcessingJob(downloadJob.id)
      setDownloadJob(updatedJob)
      setNotice('Download cancellation requested.')
    } catch (err) {
      setError(err.message || 'Could not cancel the download.')
    } finally {
      setCancelling(false)
    }
  }

  function resetProjectForm() {
    setCreatedProject(null)
    setProjectName('')
    setDescription('')
    setVideoFile(null)
    setSourceUrl('')
    setMetadata(null)
    setDownloadQuality('1080p')
    setSettings({ ...defaultSettings })
    setCaptionConfig({ ...defaultCaptionConfig })
    setDownloadJob(null)
    setTranscriptionJob(null)
    setTrackingError('')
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

  const downloadActive = activeStatuses.includes(downloadJob?.status)

  const showTranscriptionPanel =
    sourceMode === 'local' ||
    downloadJob?.status === 'completed' ||
    Boolean(transcriptionJob)

  const transcriptionCompleted =
    transcriptionJob?.status === 'completed'

  const transcriptionFailed =
    transcriptionJob?.status === 'failed'

  return (
    <div className="new-project-page">
      <section className="np-heading">
        <div>
          <span className="np-eyebrow">
            <Sparkles size={14} />
            START SOMETHING NEW
          </span>
          <h1>New Project<span>.</span></h1>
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
          <h2>{createdProject.name || projectName || 'Your new project'}</h2>
          <p>Your project has been saved in the local workspace.</p>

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
              <span>Project status</span>
              <strong>{createdProject.status || 'created'}</strong>
            </div>

            {downloadJob && (
              <div>
                <span>Download quality</span>
                <strong>
                  {downloadJob.download_quality || downloadQuality}
                </strong>
              </div>
            )}
          </div>

          {downloadJob && (
            <ProgressPanel
              job={downloadJob}
              title="Source download"
              description="Downloading your original source video"
              icon={<Download size={19} />}
            />
          )}

          {downloadActive && downloadJob && (
            <button
              type="button"
              className="np-cancel-button"
              onClick={handleCancelDownload}
              disabled={
                cancelling || downloadJob.status === 'cancelling'
              }
            >
              {cancelling ? (
                <LoaderCircle size={15} className="np-spin" />
              ) : (
                <Ban size={15} />
              )}
              {downloadJob.status === 'cancelling'
                ? 'Cancelling...'
                : 'Cancel Download'}
            </button>
          )}

          {showTranscriptionPanel && (
            <ProgressPanel
              job={transcriptionJob}
              title="Video preparation and analysis"
              description="Preparing transcript, analyzing video and combining both analyses"
              icon={<FileVideo size={19} />}
            />
          )}

          {downloadJob?.status === 'failed' && (
            <div className="np-feedback np-feedback-error">
              <Info size={17} />
              Download failed. Your project is preserved.
            </div>
          )}

          {transcriptionCompleted && (
            <div className="np-feedback np-feedback-success">
              <CheckCircle2 size={17} />
              Transcription, visual analysis and fusion completed successfully.
              Your project is ready for clip generation.
            </div>
          )}

          {transcriptionFailed && (
            <div className="np-feedback np-feedback-error">
              <Info size={17} />
              Video preparation or analysis failed. Your source video and any
              saved original transcript are preserved.
            </div>
          )}

          {trackingError && (
            <div className="np-notice">
              <RefreshCw size={16} />
              {trackingError} Status will be checked again automatically.
            </div>
          )}

          {notice && (
            <div className="np-notice">
              <CheckCircle2 size={17} />
              {notice}
            </div>
          )}

          <div className="np-success-actions">
            <NavLink
              to={`/projects/${createdProject.id}`}
              className="np-primary-button"
            >
              Open Project Workspace
              <ArrowRight size={17} />
            </NavLink>

            <NavLink to="/projects" className="np-secondary-button">
              View My Projects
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
        <form className="np-layout" onSubmit={createNewProject}>
          <div className="np-main">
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
                    <small>Upload from this device</small>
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
                    <small>Use a supported source link</small>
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
                        <span>{fileSize} - Ready to upload</span>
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
                          MP4, MOV, MKV, WEBM, M4V or AVI - Maximum 5 GB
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
                        const fileInput =
                          document.getElementById('project-video')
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
                  <label htmlFor="source-url">Video source URL</label>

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
                          <strong>{formatDuration(metadataDuration)}</strong>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="np-form-field np-download-quality">
                    <label htmlFor="download-quality">
                      <Download size={15} />
                      Source download quality
                    </label>

                    <select
                      id="download-quality"
                      value={downloadQuality}
                      onChange={(event) =>
                        setDownloadQuality(event.target.value)
                      }
                    >
                      <option value="480p">480p - Smaller file</option>
                      <option value="720p">720p - Balanced</option>
                      <option value="1080p">
                        1080p - Maximum resolution
                      </option>
                    </select>

                    <small className="np-field-help">
                      Maximum download resolution is 1080p. Generated clips
                      use the available source resolution without upscaling.
                    </small>
                  </div>

                  <div className="np-info-note">
                    <Info size={17} />
                    <span>
                      Creating a URL project starts downloading the source.
                      Transcription and video analysis start automatically
                      after download.
                    </span>
                  </div>
                </div>
              )}
            </section>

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
                  onChange={(event) =>
                    setProjectName(event.target.value)
                  }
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
                  onChange={(event) =>
                    setDescription(event.target.value)
                  }
                />
              </div>
            </section>

            <section className="np-panel">
              <div className="np-panel-heading">
                <div className="np-step-number">03</div>
                <div>
                  <h2>Clip generation settings</h2>
                  <p>
                    Configure your clips before starting generation.
                  </p>
                </div>
              </div>

              <div className="np-settings-grid">
                <div className="np-form-field">
                  <label htmlFor="clip-duration">
                    <Clock3 size={15} /> Clip duration
                  </label>
                  <select
                    id="clip-duration"
                    value={settings.clip_duration}
                    onChange={(event) =>
                      updateSetting('clip_duration', event.target.value)
                    }
                  >
                    <option value="15-30">15-30 seconds</option>
                    <option value="30-60">30-60 seconds</option>
                    <option value="60-90">60-90 seconds</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="clip-count">
                    <Film size={15} /> Number of clips
                  </label>
                  <select
                    id="clip-count"
                    value={settings.number_of_clips}
                    onChange={(event) =>
                      updateSetting('number_of_clips', event.target.value)
                    }
                  >
                    <option value="3">3 clips</option>
                    <option value="5">5 clips</option>
                    <option value="10">10 clips</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="video-format">
                    <Clapperboard size={15} /> Video format
                  </label>
                  <select
                    id="video-format"
                    value={settings.video_format}
                    onChange={(event) =>
                      updateSetting('video_format', event.target.value)
                    }
                  >
                    <option value="9:16">9:16 - Shorts / Reels</option>
                    <option value="16:9">16:9 - Landscape</option>
                    <option value="1:1">1:1 - Square</option>
                  </select>
                </div>

                <div className="np-form-field">
                  <label htmlFor="caption-language">
                    <Sparkles size={15} /> Caption language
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

                <div className="np-form-field np-caption-style-field">
                  <label htmlFor="caption-animation">Caption animation</label>
                  <select
                    id="caption-animation"
                    value={captionConfig.animation}
                    onChange={(event) =>
                      updateCaptionConfig(
                        'animation',
                        event.target.value
                      )
                    }
                  >
                    {captionAnimationOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>

                  <small className="np-field-help">
                    {
                      captionAnimationOptions.find(
                        (option) =>
                          option.value === captionConfig.animation
                      )?.description
                    }
                  </small>
                </div>
              </div>

              <div className="np-checkbox-list">
                <label className="np-checkbox-option">
                  <input
                    type="checkbox"
                    checked={settings.captions_enabled}
                    onChange={(event) =>
                      updateSetting(
                        'captions_enabled',
                        event.target.checked
                      )
                    }
                  />
                  <span className="np-custom-check">
                    <Check size={13} />
                  </span>
                  <span className="np-checkbox-copy">
                    <strong>Enable generated captions</strong>
                    <small>
                      Add synchronized captions to generated clips.
                    </small>
                  </span>
                </label>
              </div>

              <div className="np-toggle-heading">
                <h3>Additional content</h3>
                <p>
                  Choose what information should be prepared for your clips.
                </p>
              </div>

              <div className="np-checkbox-list">
                {[
                  [
                    'generate_titles',
                    'Generate titles',
                    'Create suggested titles for clips',
                  ],
                  [
                    'generate_descriptions',
                    'Generate descriptions',
                    'Create descriptions for clips',
                  ],
                  [
                    'generate_tags',
                    'Generate tags',
                    'Suggest relevant video tags',
                  ],
                ].map(([key, title, subtitle]) => (
                  <label className="np-checkbox-option" key={key}>
                    <input
                      type="checkbox"
                      checked={settings[key]}
                      onChange={(event) =>
                        updateSetting(key, event.target.checked)
                      }
                    />
                    <span className="np-custom-check">
                      <Check size={13} />
                    </span>
                    <span className="np-checkbox-copy">
                      <strong>{title}</strong>
                      <small>{subtitle}</small>
                    </span>
                  </label>
                ))}
              </div>
            </section>
          </div>

          <aside className="np-sidebar">
            <section className="np-summary-panel">
              <div className="np-summary-top-icon">
                <Sparkles size={21} />
              </div>
              <span className="np-eyebrow">PROJECT SUMMARY</span>
              <h2>Ready to create?</h2>
              <p>
                Review your source and settings before generating your clips.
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

              {sourceMode === 'url' && (
                <div className="np-summary-row">
                  <span>Download quality</span>
                  <strong>{downloadQuality}</strong>
                </div>
              )}

              <div className="np-summary-row">
                <span>Clip length</span>
                <strong>{settings.clip_duration} sec</strong>
              </div>

              <div className="np-summary-row">
                <span>Number of clips</span>
                <strong>{settings.number_of_clips}</strong>
              </div>

              <div className="np-summary-row">
                <span>Format</span>
                <strong>{settings.video_format}</strong>
              </div>

              <div className="np-summary-row">
                <span>Captions</span>
                <strong>
                  {settings.captions_enabled ? 'Enabled' : 'Disabled'}
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Caption style</span>
                <strong>
                  {
                    captionAnimationOptions.find(
                      (option) =>
                        option.value === captionConfig.animation
                    )?.label || 'Pop'
                  }
                </strong>
              </div>

              <div className="np-summary-row">
                <span>Layout</span>
                <strong>Blur Background</strong>
              </div>

              <div className="np-summary-note">
                <Info size={17} />
                <span>
                  One click saves your project and settings, starts video
                  preparation and opens your Processing Workspace.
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
                    Preparing Project...
                  </>
                ) : (
                  <>
                    Generate Clips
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
