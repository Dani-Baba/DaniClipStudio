
import { useEffect, useState } from 'react'
import {
  Sparkles,
  WandSparkles,
  Film,
  Scissors,
  Clock3,
  Captions,
  MonitorPlay,
  FolderOpen,
  ArrowRight,
  CheckCircle2,
  Zap,
  Target,
  Play,
  LockKeyhole,
  Info,
  Layers3,
  Upload,
  Link as LinkIcon,
  RefreshCw,
  Video,
  FileVideo,
  AlertCircle,
} from 'lucide-react'

import useProjects from '../hooks/useProjects'

import {
  getSourceMetadata,
  createProjectFromUrl,
  uploadLocalVideo,
  saveProjectGenerationSettings,
  getProcessingJob,
  getProject,
} from '../services/api'

import './AIViralClips.css'

function SlidersIcon() {
  return <Scissors size={19} />
}

const workflowSteps = [
  {
    number: '01',
    title: 'Choose your video',
    description:
      'Upload a video, paste a supported URL or select an existing project.',
    icon: FolderOpen,
  },
  {
    number: '02',
    title: 'Configure your clips',
    description:
      'Choose your preferred style, duration, format and captions.',
    icon: SlidersIcon,
  },
  {
    number: '03',
    title: 'Review your clips',
    description:
      'Your generated clips will appear here when generation is available.',
    icon: Film,
  },
]

const initialSettings = {
  clip_duration: 'auto',
  number_of_clips: '5',
  video_format: '9:16',
  caption_language: 'english',
  viral_moment_style: 'balanced',
  generate_titles: true,
  generate_descriptions: true,
  generate_tags: true,
}

function getProjectId(project) {
  return project?.id ?? project?.project_id ?? null
}

function getProjectName(project) {
  return (
    project?.name ||
    project?.project_name ||
    project?.title ||
    `Project ${getProjectId(project) ?? ''}`
  )
}

function getProjectSource(project) {
  return project?.source_type || (project?.source_url ? 'url' : 'local')
}

function normalizeJobResponse(result) {
  return result?.job || result?.processing_job || result
}

function formatJobStatus(status) {
  const labels = {
    queued: 'Waiting in queue',
    processing: 'Downloading video',
    completed: 'Download complete',
    failed: 'Download failed',
    interrupted: 'Download interrupted',
    cancelled: 'Download cancelled',
  }

  return labels[status] || status || 'Checking download status'
}

export default function AIViralClips() {
  const {
    projects,
    loading: projectsLoading,
    error: projectsError,
    refreshProjects,
  } = useProjects()

  const [sourceMode, setSourceMode] = useState('existing')
  const [selectedProject, setSelectedProject] = useState(null)

  const [videoFile, setVideoFile] = useState(null)
  const [projectName, setProjectName] = useState('')
  const [sourceUrl, setSourceUrl] = useState('')
  const [sourceMetadata, setSourceMetadata] = useState(null)

  const [clipStyle, setClipStyle] = useState('balanced')
  const [clipDuration, setClipDuration] = useState('auto')
  const [clipCount, setClipCount] = useState('5')
  const [aspectRatio, setAspectRatio] = useState('9:16')
  const [captions, setCaptions] = useState(true)

  const [busy, setBusy] = useState(false)
  const [checkingUrl, setCheckingUrl] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [downloadJob, setDownloadJob] = useState(null)

  const settings = {
    ...initialSettings,
    clip_duration: clipDuration,
    number_of_clips: clipCount,
    video_format: aspectRatio,
    viral_moment_style: clipStyle,
  }

  // Monitor the actual backend download job.
  useEffect(() => {
    const jobId = downloadJob?.id
    const projectId = downloadJob?.project_id
    const currentProgress = downloadJob?.progress ?? 0
    const currentStatus = downloadJob?.status

    if (!jobId) return

    const terminalStatuses = [
      'completed',
      'failed',
      'interrupted',
      'cancelled',
    ]

    if (terminalStatuses.includes(currentStatus)) return

    let cancelled = false
    let timeoutId

    async function checkJob() {
      try {
        const result = await getProcessingJob(jobId)
        const job = normalizeJobResponse(result)

        if (cancelled || !job) return

        const updatedJob = {
          ...job,
          id: job.id ?? jobId,
          project_id: job.project_id ?? projectId,
          progress: Number(job.progress ?? currentProgress),
        }

        setDownloadJob((previousJob) => ({
          ...previousJob,
          ...updatedJob,
        }))

        if (job.status === 'completed') {
          setNotice(
            'Source video downloaded successfully. Your project is ready.'
          )
          setError('')

          await refreshProjects()

          if (cancelled) return

          if (updatedJob.project_id) {
            try {
              const projectResult = await getProject(
                updatedJob.project_id
              )

              const refreshedProject =
                projectResult?.project || projectResult

              if (
                !cancelled &&
                getProjectId(refreshedProject)
              ) {
                setSelectedProject(refreshedProject)
              }
            } catch (projectError) {
              console.error(
                'Could not refresh downloaded project:',
                projectError
              )
            }
          }

          return
        }

        if (job.status === 'failed') {
          setNotice('')
          setError(
            job.error_message ||
              'The source video download failed.'
          )

          await refreshProjects()
          return
        }

        if (
          job.status === 'interrupted' ||
          job.status === 'cancelled'
        ) {
          setNotice('')
          setError(
            job.error_message ||
              `The download was ${job.status}.`
          )

          await refreshProjects()
          return
        }

        timeoutId = setTimeout(checkJob, 1800)
      } catch (err) {
        if (cancelled) return

        console.error('Download status check failed:', err)
        timeoutId = setTimeout(checkJob, 3000)
      }
    }

    timeoutId = setTimeout(checkJob, 1200)

    return () => {
      cancelled = true
      clearTimeout(timeoutId)
    }
  }, [
    downloadJob?.id,
    downloadJob?.status,
    downloadJob?.project_id,
    downloadJob?.progress,
    refreshProjects,
  ])

  function changeSourceMode(mode) {
    setSourceMode(mode)
    setError('')
    setNotice('')
    setSourceMetadata(null)
  }

  function selectExistingProject(project) {
    setSelectedProject(project)
    setError('')
    setNotice(`Selected project: ${getProjectName(project)}`)
  }

  async function checkVideoUrl() {
    if (!sourceUrl.trim()) {
      setError('Please enter a video URL.')
      return
    }

    setCheckingUrl(true)
    setError('')
    setNotice('')
    setSourceMetadata(null)

    try {
      const result = await getSourceMetadata(sourceUrl.trim())
      const metadata = result?.metadata || result

      setSourceMetadata(metadata)

      if (metadata?.title) {
        setProjectName(metadata.title)
      }

      setNotice(
        'URL validated. You can now create the source project.'
      )
    } catch (err) {
      setError(err.message || 'Could not validate this video URL.')
    } finally {
      setCheckingUrl(false)
    }
  }

  async function saveSettingsForProject(project) {
    const projectId = getProjectId(project)

    if (!projectId) {
      throw new Error(
        'Project was created, but its ID could not be identified.'
      )
    }

    await saveProjectGenerationSettings(projectId, settings)
  }

  async function createLocalSource() {
    if (!videoFile) {
      setError('Please choose a video file first.')
      return
    }

    const name =
      projectName.trim() ||
      videoFile.name.replace(/\.[^/.]+$/, '')

    setBusy(true)
    setError('')
    setNotice('')

    try {
      const result = await uploadLocalVideo({
        projectName: name,
        description: 'Created from AI Viral Clips workspace.',
        videoFile,
      })

      const project = result?.project || result

      if (!getProjectId(project)) {
        throw new Error(
          'Upload completed, but the project ID was not returned.'
        )
      }

      await saveSettingsForProject(project)
      await refreshProjects()

      setSelectedProject(project)
      setVideoFile(null)

      setNotice(
        'Video uploaded and project created successfully.'
      )
    } catch (err) {
      setError(err.message || 'Could not upload this video.')
    } finally {
      setBusy(false)
    }
  }

  async function createUrlSource() {
    if (!sourceUrl.trim()) {
      setError('Please enter a video URL.')
      return
    }

    if (!sourceMetadata) {
      setError('Please validate the video URL first.')
      return
    }

    setBusy(true)
    setError('')
    setNotice('')
    setDownloadJob(null)

    try {
      const result = await createProjectFromUrl(
        sourceUrl.trim()
      )

      const project = result?.project || result
      const job = result?.download_job

      if (!getProjectId(project)) {
        throw new Error(
          'Project creation did not return a valid project ID.'
        )
      }

      setSelectedProject(project)

      if (job?.id) {
        setDownloadJob({
          ...job,
          id: job.id,
          project_id:
            job.project_id ?? getProjectId(project),
          status: job.status || 'queued',
          progress: Number(job.progress || 0),
        })
      }

      await saveSettingsForProject(project)
      await refreshProjects()

      if (job?.id) {
        setNotice(
          'Project created. Source video download has been queued.'
        )
      } else {
        setNotice(
          'Project created, but the download job was not returned by the server.'
        )
      }
    } catch (err) {
      setError(
        err.message || 'Could not create a project from this URL.'
      )
    } finally {
      setBusy(false)
    }
  }

  const selectedProjectName = selectedProject
    ? getProjectName(selectedProject)
    : 'No project selected'

  const downloadProgress = Math.max(
    0,
    Math.min(100, Number(downloadJob?.progress || 0))
  )

  const downloadIsActive =
    downloadJob &&
    ['queued', 'processing'].includes(downloadJob.status)

  return (
    <div className="viral-page">
      <header className="viral-heading">
        <div>
          <span className="viral-eyebrow">
            <Sparkles size={14} />
            AI-POWERED WORKSPACE
          </span>

          <h1>AI Viral Clips</h1>

          <p>
            Turn your long videos into engaging short-form content.
            Find the moments worth sharing.
          </p>
        </div>

        <div className="viral-status">
          <span className="viral-status-dot" />
          GENERATION PIPELINE IN DEVELOPMENT
        </div>
      </header>

      <section className="viral-hero">
        <div className="viral-hero-content">
          <div className="viral-hero-tag">
            <WandSparkles size={14} />
            YOUR NEXT VIRAL MOMENT STARTS HERE
          </div>

          <h2>
            Let AI find your
            <span> best moments.</span>
          </h2>

          <p>
            Choose your source video, configure your preferences and prepare
            short-form content for YouTube Shorts, TikTok and Instagram Reels.
          </p>

          <div className="viral-hero-features">
            <span>
              <CheckCircle2 size={15} />
              Smart moment discovery
            </span>
            <span>
              <CheckCircle2 size={15} />
              Short-form ready formats
            </span>
            <span>
              <CheckCircle2 size={15} />
              Editable captions
            </span>
          </div>
        </div>

        <div className="viral-hero-visual">
          <div className="viral-visual-glow" />

          <div className="viral-visual-card">
            <div className="viral-visual-top">
              <span>
                <Sparkles size={15} />
                AI MOMENT ANALYSIS
              </span>
              <span className="viral-visual-indicator">
                PREVIEW
              </span>
            </div>

            <div className="viral-video-placeholder">
              <div className="viral-video-grid" />
              <div className="viral-play-circle">
                <Play size={23} fill="currentColor" />
              </div>
              <span className="viral-video-label">
                VIDEO PREVIEW
              </span>
            </div>

            <div className="viral-timeline">
              <div className="viral-timeline-label">
                <span>Moment detection preview</span>
                <span>VIDEO TIMELINE</span>
              </div>

              <div className="viral-timeline-track">
                <span className="viral-timeline-mark mark-one" />
                <span className="viral-timeline-mark mark-two" />
                <span className="viral-timeline-mark mark-three" />
                <span className="viral-timeline-mark mark-four" />
              </div>
            </div>
          </div>

          <div className="viral-floating-badge">
            <Zap size={15} />
            Smart highlights
          </div>
        </div>
      </section>

      <section className="viral-workflow-section">
        <div className="viral-section-heading">
          <div>
            <span className="viral-section-eyebrow">
              SIMPLE WORKFLOW
            </span>
            <h2>From long video to short clips</h2>
          </div>

          <span className="viral-step-count">3 STEPS</span>
        </div>

        <div className="viral-workflow-grid">
          {workflowSteps.map((step, index) => {
            const StepIcon = step.icon

            return (
              <article
                className="viral-workflow-card"
                key={step.number}
              >
                <div className="viral-workflow-card-top">
                  <div className="viral-workflow-icon">
                    <StepIcon size={20} />
                  </div>
                  <span>{step.number}</span>
                </div>

                <h3>{step.title}</h3>
                <p>{step.description}</p>

                {index < workflowSteps.length - 1 && (
                  <ArrowRight
                    className="viral-workflow-arrow"
                    size={17}
                  />
                )}
              </article>
            )
          })}
        </div>
      </section>

      <section className="viral-source-section">
        <div className="viral-section-heading">
          <div>
            <span className="viral-section-eyebrow">
              STEP 01 · VIDEO SOURCE
            </span>

            <h2>Choose your source video</h2>

            <p>
              Upload a video, use a supported URL or select an existing project.
            </p>
          </div>

          <div className="viral-config-icon">
            <Video size={19} />
          </div>
        </div>

        <div className="viral-source-workspace">
          <div
            className="viral-source-tabs"
            role="tablist"
            aria-label="Video source type"
          >
            <button
              type="button"
              className={sourceMode === 'existing' ? 'active' : ''}
              onClick={() => changeSourceMode('existing')}
            >
              <FolderOpen size={17} />
              Existing project
            </button>

            <button
              type="button"
              className={sourceMode === 'upload' ? 'active' : ''}
              onClick={() => changeSourceMode('upload')}
            >
              <Upload size={17} />
              Upload video
            </button>

            <button
              type="button"
              className={sourceMode === 'url' ? 'active' : ''}
              onClick={() => changeSourceMode('url')}
            >
              <LinkIcon size={17} />
              Video URL
            </button>
          </div>

          <div className="viral-source-content">
            {sourceMode === 'existing' && (
              <div className="viral-existing-source">
                <div className="viral-source-content-heading">
                  <div>
                    <h3>Your projects</h3>
                    <p>
                      Select a project that already contains your source video.
                    </p>
                  </div>

                  <button
                    type="button"
                    className="viral-refresh-button"
                    onClick={refreshProjects}
                    disabled={projectsLoading}
                    aria-label="Refresh projects"
                  >
                    <RefreshCw
                      size={15}
                      className={
                        projectsLoading ? 'viral-spinning' : ''
                      }
                    />
                    Refresh
                  </button>
                </div>

                {projectsLoading ? (
                  <div className="viral-source-message">
                    <RefreshCw
                      size={18}
                      className="viral-spinning"
                    />
                    Loading your projects...
                  </div>
                ) : projectsError ? (
                  <div className="viral-source-message error">
                    <AlertCircle size={18} />
                    {projectsError}
                  </div>
                ) : projects.length === 0 ? (
                  <div className="viral-source-empty">
                    <FolderOpen size={29} />
                    <strong>No projects found</strong>
                    <p>
                      Upload a video or create a project using a supported URL.
                    </p>
                  </div>
                ) : (
                  <div className="viral-project-list">
                    {projects.map((project) => {
                      const projectId = getProjectId(project)

                      const isSelected =
                        String(getProjectId(selectedProject)) ===
                        String(projectId)

                      return (
                        <button
                          type="button"
                          className={`viral-project-option ${
                            isSelected ? 'active' : ''
                          }`}
                          key={projectId}
                          onClick={() =>
                            selectExistingProject(project)
                          }
                        >
                          <span className="viral-project-option-icon">
                            <FileVideo size={19} />
                          </span>

                          <span className="viral-project-option-info">
                            <strong>
                              {getProjectName(project)}
                            </strong>

                            <small>
                              {getProjectSource(project)} source
                              {project?.status
                                ? ` · ${project.status}`
                                : ''}
                            </small>
                          </span>

                          <span className="viral-project-option-check">
                            {isSelected && (
                              <CheckCircle2 size={19} />
                            )}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                )}
              </div>
            )}

            {sourceMode === 'upload' && (
              <div className="viral-upload-source">
                <label
                  className="viral-field-label"
                  htmlFor="viral-project-name"
                >
                  Project name
                </label>

                <input
                  id="viral-project-name"
                  className="viral-source-input"
                  type="text"
                  placeholder="Enter a project name (optional)"
                  value={projectName}
                  onChange={(event) =>
                    setProjectName(event.target.value)
                  }
                />

                <label
                  className="viral-upload-dropzone"
                  htmlFor="viral-video-file"
                >
                  <span className="viral-upload-icon">
                    <Upload size={25} />
                  </span>

                  <strong>
                    {videoFile
                      ? videoFile.name
                      : 'Choose a video from your PC'}
                  </strong>

                  <small>
                    {videoFile
                      ? `${(videoFile.size / (1024 * 1024)).toFixed(1)} MB · Ready to upload`
                      : 'MP4, MOV, MKV, WEBM, M4V or AVI'}
                  </small>

                  <span className="viral-upload-browse">
                    Browse video
                  </span>

                  <input
                    id="viral-video-file"
                    type="file"
                    accept=".mp4,.mov,.mkv,.webm,.m4v,.avi,video/*"
                    onChange={(event) => {
                      setVideoFile(
                        event.target.files?.[0] || null
                      )
                      setError('')
                    }}
                  />
                </label>

                <button
                  type="button"
                  className="viral-primary-button"
                  onClick={createLocalSource}
                  disabled={!videoFile || busy}
                >
                  {busy ? (
                    <RefreshCw
                      size={17}
                      className="viral-spinning"
                    />
                  ) : (
                    <Upload size={17} />
                  )}

                  {busy
                    ? 'Uploading video...'
                    : 'Upload and select video'}
                </button>
              </div>
            )}

            {sourceMode === 'url' && (
              <div className="viral-url-source">
                <label
                  className="viral-field-label"
                  htmlFor="viral-video-url"
                >
                  Video URL
                </label>

                <div className="viral-url-input-row">
                  <input
                    id="viral-video-url"
                    className="viral-source-input"
                    type="url"
                    placeholder="Paste YouTube, Twitch or other supported video URL"
                    value={sourceUrl}
                    onChange={(event) => {
                      setSourceUrl(event.target.value)
                      setSourceMetadata(null)
                      setError('')
                      setNotice('')
                    }}
                  />

                  <button
                    type="button"
                    className="viral-secondary-button"
                    onClick={checkVideoUrl}
                    disabled={
                      !sourceUrl.trim() ||
                      checkingUrl ||
                      busy ||
                      downloadIsActive
                    }
                  >
                    {checkingUrl ? (
                      <RefreshCw
                        size={16}
                        className="viral-spinning"
                      />
                    ) : (
                      <CheckCircle2 size={16} />
                    )}

                    {checkingUrl ? 'Checking...' : 'Check URL'}
                  </button>
                </div>

                {sourceMetadata && (
                  <div className="viral-url-metadata">
                    <CheckCircle2 size={18} />

                    <div>
                      <strong>
                        {sourceMetadata.title ||
                          'Video URL validated'}
                      </strong>

                      <small>
                        {sourceMetadata.duration
                          ? `Duration: ${sourceMetadata.duration} seconds`
                          : 'Source metadata retrieved successfully'}
                      </small>
                    </div>
                  </div>
                )}

                <label
                  className="viral-field-label"
                  htmlFor="viral-url-project-name"
                >
                  Project name
                </label>

                <input
                  id="viral-url-project-name"
                  className="viral-source-input"
                  type="text"
                  placeholder="Project name"
                  value={projectName}
                  onChange={(event) =>
                    setProjectName(event.target.value)
                  }
                />

                <button
                  type="button"
                  className="viral-primary-button"
                  onClick={createUrlSource}
                  disabled={
                    !sourceMetadata ||
                    busy ||
                    downloadIsActive
                  }
                >
                  {busy ? (
                    <RefreshCw
                      size={17}
                      className="viral-spinning"
                    />
                  ) : (
                    <FolderOpen size={17} />
                  )}

                  {busy
                    ? 'Creating project...'
                    : 'Create project and download video'}
                </button>

                <p className="viral-url-disclaimer">
                  <Info size={14} />
                  After project creation, the source video downloads
                  automatically in the background. Keep DaniClip Studio
                  running until it finishes.
                </p>
              </div>
            )}

            {error && (
              <div className="viral-feedback error">
                <AlertCircle size={16} />
                {error}
              </div>
            )}

            {notice && !error && (
              <div className="viral-feedback success">
                <CheckCircle2 size={16} />
                {notice}
              </div>
            )}
          </div>

          <div
            className={`viral-selected-source ${
              selectedProject ? 'has-selection' : ''
            }`}
          >
            <div className="viral-selected-source-icon">
              {selectedProject ? (
                <CheckCircle2 size={19} />
              ) : (
                <Film size={19} />
              )}
            </div>

            <div>
              <small>SELECTED SOURCE PROJECT</small>
              <strong>{selectedProjectName}</strong>

              {selectedProject && (
                <span>
                  Project ID: {getProjectId(selectedProject)}
                  {selectedProject.source_type
                    ? ` · ${selectedProject.source_type}`
                    : ''}
                </span>
              )}
            </div>
          </div>

          {downloadJob && (
            <div className="viral-download-status">
              <div className="viral-download-status-heading">
                <div>
                  <strong>Source video download</strong>
                  <span>
                    {formatJobStatus(downloadJob.status)}
                  </span>
                </div>

                <strong>{downloadProgress}%</strong>
              </div>

              <div
                className="viral-download-progress-track"
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={downloadProgress}
                aria-label="Video download progress"
              >
                <div
                  className="viral-download-progress-fill"
                  style={{
                    width: `${downloadProgress}%`,
                  }}
                />
              </div>

              {downloadIsActive && (
                <p className="viral-download-help">
                  <RefreshCw
                    size={14}
                    className="viral-spinning"
                  />
                  Download is running in the background. You can
                  continue using this page.
                </p>
              )}

              {downloadJob.status === 'completed' && (
                <p className="viral-download-help success">
                  <CheckCircle2 size={14} />
                  Video saved successfully in your project storage.
                </p>
              )}

              {[
                'failed',
                'interrupted',
                'cancelled',
              ].includes(downloadJob.status) && (
                <p className="viral-download-help error">
                  <AlertCircle size={14} />
                  {downloadJob.error_message ||
                    'The download did not complete.'}
                </p>
              )}
            </div>
          )}
        </div>
      </section>

      <section className="viral-config-layout">
        <div className="viral-config-main">
          <div className="viral-section-heading">
            <div>
              <span className="viral-section-eyebrow">
                STEP 02 · CONFIGURATION
              </span>

              <h2>Prepare your clip settings</h2>
              <p>Choose how you want your AI clips to look.</p>
            </div>

            <div className="viral-config-icon">
              <SlidersIcon />
            </div>
          </div>

          <div className="viral-config-panel">
            <div className="viral-config-panel-heading">
              <div className="viral-config-panel-icon">
                <Target size={19} />
              </div>

              <div>
                <h3>Viral moment style</h3>
                <p>
                  Choose the type of moments AI should prioritize.
                </p>
              </div>
            </div>

            <div className="viral-style-options">
              <button
                type="button"
                className={`viral-style-option ${
                  clipStyle === 'balanced' ? 'active' : ''
                }`}
                onClick={() => setClipStyle('balanced')}
              >
                <span className="viral-style-icon">
                  <Layers3 size={19} />
                </span>

                <span>
                  <strong>Balanced</strong>
                  <small>A mix of engaging moments</small>
                </span>

                <span className="viral-option-check">
                  {clipStyle === 'balanced' && (
                    <CheckCircle2 size={17} />
                  )}
                </span>
              </button>

              <button
                type="button"
                className={`viral-style-option ${
                  clipStyle === 'engagement' ? 'active' : ''
                }`}
                onClick={() => setClipStyle('engagement')}
              >
                <span className="viral-style-icon">
                  <Zap size={19} />
                </span>

                <span>
                  <strong>High engagement</strong>
                  <small>Hooks, reactions and highlights</small>
                </span>

                <span className="viral-option-check">
                  {clipStyle === 'engagement' && (
                    <CheckCircle2 size={17} />
                  )}
                </span>
              </button>

              <button
                type="button"
                className={`viral-style-option ${
                  clipStyle === 'funny' ? 'active' : ''
                }`}
                onClick={() => setClipStyle('funny')}
              >
                <span className="viral-style-icon">
                  <Sparkles size={19} />
                </span>

                <span>
                  <strong>Funny moments</strong>
                  <small>
                    Humor, reactions and unexpected moments
                  </small>
                </span>

                <span className="viral-option-check">
                  {clipStyle === 'funny' && (
                    <CheckCircle2 size={17} />
                  )}
                </span>
              </button>
            </div>

            <div className="viral-config-divider" />

            <div className="viral-settings-grid">
              <label className="viral-setting-field">
                <span>
                  <Clock3 size={15} />
                  Clip duration
                </span>

                <select
                  value={clipDuration}
                  onChange={(event) =>
                    setClipDuration(event.target.value)
                  }
                >
                  <option value="auto">Automatic</option>
                  <option value="15-30">15–30 seconds</option>
                  <option value="30-60">30–60 seconds</option>
                  <option value="60-90">60–90 seconds</option>
                </select>
              </label>

              <label className="viral-setting-field">
                <span>
                  <Film size={15} />
                  Number of clips
                </span>

                <select
                  value={clipCount}
                  onChange={(event) =>
                    setClipCount(event.target.value)
                  }
                >
                  <option value="auto">Automatic</option>
                  <option value="3">3 clips</option>
                  <option value="5">5 clips</option>
                  <option value="10">10 clips</option>
                </select>
              </label>

              <label className="viral-setting-field">
                <span>
                  <MonitorPlay size={15} />
                  Video format
                </span>

                <select
                  value={aspectRatio}
                  onChange={(event) =>
                    setAspectRatio(event.target.value)
                  }
                >
                  <option value="9:16">9:16 — Vertical</option>
                  <option value="16:9">16:9 — Landscape</option>
                  <option value="1:1">1:1 — Square</option>
                </select>
              </label>

              <div className="viral-setting-field">
                <span>
                  <Captions size={15} />
                  Captions
                </span>

                <button
                  type="button"
                  className={`viral-toggle ${
                    captions ? 'enabled' : ''
                  }`}
                  onClick={() => setCaptions(!captions)}
                  aria-pressed={captions}
                >
                  <span />
                  {captions ? 'Enabled' : 'Disabled'}
                </button>
              </div>
            </div>
          </div>

          <div className="viral-integration-note">
            <Info size={17} />

            <div>
              <strong>
                Clip generation is not connected yet
              </strong>

              <p>
                Source selection, downloading and project settings
                are being integrated first. AI moment detection,
                clip extraction and rendering will be connected
                before Generate Clips is enabled.
              </p>
            </div>
          </div>
        </div>

        <aside className="viral-config-sidebar">
          <div className="viral-summary-card">
            <div className="viral-summary-heading">
              <Sparkles size={17} />
              <h3>Generation summary</h3>
            </div>

            <div className="viral-summary-row">
              <span>Source project</span>
              <strong>
                {selectedProject
                  ? selectedProjectName
                  : 'Not selected'}
              </strong>
            </div>

            <div className="viral-summary-row">
              <span>Moment style</span>
              <strong>
                {clipStyle === 'balanced'
                  ? 'Balanced'
                  : clipStyle === 'engagement'
                    ? 'High engagement'
                    : 'Funny moments'}
              </strong>
            </div>

            <div className="viral-summary-row">
              <span>Duration</span>
              <strong>
                {clipDuration === 'auto'
                  ? 'Automatic'
                  : `${clipDuration} sec`}
              </strong>
            </div>

            <div className="viral-summary-row">
              <span>Number of clips</span>
              <strong>
                {clipCount === 'auto'
                  ? 'Automatic'
                  : clipCount}
              </strong>
            </div>

            <div className="viral-summary-row">
              <span>Format</span>
              <strong>{aspectRatio}</strong>
            </div>

            <div className="viral-summary-row">
              <span>Captions</span>
              <strong>
                {captions ? 'Enabled' : 'Disabled'}
              </strong>
            </div>

            <div className="viral-summary-footer">
              <LockKeyhole size={14} />
              Your projects stay on your local device.
            </div>
          </div>

          <div className="viral-generation-placeholder">
            <div className="viral-generation-placeholder-icon">
              <Sparkles size={23} />
            </div>

            <strong>Ready for the next stage</strong>

            <p>
              Once the complete generation pipeline is connected,
              you will start processing your selected video with
              one action.
            </p>

            <button type="button" disabled>
              <WandSparkles size={17} />
              Generate Clips · Coming soon
            </button>
          </div>
        </aside>
      </section>
    </div>
  )
}
