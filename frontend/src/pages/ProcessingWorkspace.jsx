

import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  ArrowLeft,
  CheckCircle2,
  Circle,
  Clock3,
  Film,
  LoaderCircle,
  RefreshCw,
  XCircle,
  ChevronDown,
  ChevronUp,
  Pencil,
  Image as ImageIcon,
} from 'lucide-react'

import {
  getProject,
  getProjectSourceVideoUrl,
  getProcessingJobs,
  getGeneratedClips,
  getGeneratedClipVideoUrl,
  generateProjectClips,
} from '../services/api'

import StatusBadge from '../components/StatusBadge'
import ClipPlayerEditor from '../components/ClipPlayerEditor'
import '../components/ClipPlayerEditor.css'
import formatDate from '../utils/formatDate'
import './ProcessingWorkspace.css'

function getStatusText(status) {
  const labels = {
    queued: 'Waiting in queue',
    pending: 'Waiting in queue',
    processing: 'In progress',
    cancelling: 'Cancelling',
    completed: 'Completed',
    failed: 'Failed',
    cancelled: 'Cancelled',
  }

  return labels[status] || status || 'Waiting'
}

function isActive(status) {
  return ['queued', 'pending', 'processing', 'cancelling'].includes(
    String(status || '').toLowerCase()
  )
}

function isCompleted(status) {
  return String(status || '').toLowerCase() === 'completed'
}

function isFailed(status) {
  return ['failed', 'cancelled'].includes(
    String(status || '').toLowerCase()
  )
}

function getProgress(job) {
  if (
    job?.progress === null ||
    job?.progress === undefined ||
    job?.progress === ''
  ) {
    return null
  }

  const value = Number(job.progress)

  if (!Number.isFinite(value)) {
    return null
  }

  return Math.max(0, Math.min(100, value))
}

/* Generates a real thumbnail from this clip's own MP4. */
function ClipThumbnail({ clip }) {
  const [thumbnail, setThumbnail] = useState('')
  const [thumbnailError, setThumbnailError] = useState(false)

  useEffect(() => {
    let cancelled = false
    let video = null

    setThumbnail('')
    setThumbnailError(false)

    if (!clip?.id || !isCompleted(clip.status)) {
      return undefined
    }

    video = document.createElement('video')
    video.preload = 'auto'
    video.muted = true
    video.playsInline = true

    const drawThumbnail = () => {
      if (cancelled || !video || !video.videoWidth || !video.videoHeight) {
        return
      }

      try {
        const canvas = document.createElement('canvas')
        canvas.width = video.videoWidth
        canvas.height = video.videoHeight

        const context = canvas.getContext('2d')
        if (!context) {
          setThumbnailError(true)
          return
        }

        context.drawImage(video, 0, 0, canvas.width, canvas.height)

        const image = canvas.toDataURL('image/jpeg', 0.82)

        if (!cancelled) {
          setThumbnail(image)
        }
      } catch {
        if (!cancelled) {
          setThumbnailError(true)
        }
      }
    }

    const handleMetadata = () => {
      if (!video) return

      const duration = Number(video.duration)
      const previewTime = Number.isFinite(duration) && duration > 1
        ? Math.min(1, duration / 2)
        : 0

      if (previewTime > 0) {
        try {
          video.currentTime = previewTime
        } catch {
          drawThumbnail()
        }
      } else {
        drawThumbnail()
      }
    }

    const handleError = () => {
      if (!cancelled) {
        setThumbnailError(true)
      }
    }

    video.addEventListener('loadedmetadata', handleMetadata)
    video.addEventListener('seeked', drawThumbnail)
    video.addEventListener('loadeddata', drawThumbnail)
    video.addEventListener('error', handleError)

    video.src = getGeneratedClipVideoUrl(clip.id)
    video.load()

    return () => {
      cancelled = true

      if (video) {
        video.pause()
        video.removeAttribute('src')
        video.load()
        video.removeEventListener('loadedmetadata', handleMetadata)
        video.removeEventListener('seeked', drawThumbnail)
        video.removeEventListener('loadeddata', drawThumbnail)
        video.removeEventListener('error', handleError)
      }
    }
  }, [clip?.id, clip?.status])

  return (
    <div
      className="pw-clip-thumbnail"
      style={{
        width: '100%',
        aspectRatio: '16 / 9',
        position: 'relative',
        overflow: 'hidden',
        borderRadius: '12px',
        background: '#171322',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {thumbnail ? (
        <img
          src={thumbnail}
          alt={`Preview of ${clip.title || `clip ${clip.id}`}`}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            display: 'block',
          }}
        />
      ) : (
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: '8px',
            color: '#aaa2bd',
          }}
        >
          {thumbnailError ? (
            <ImageIcon size={27} />
          ) : isCompleted(clip.status) ? (
            <LoaderCircle className="pw-spin" size={25} />
          ) : (
            <Film size={27} />
          )}

          <small>
            {thumbnailError
              ? 'Preview unavailable'
              : isCompleted(clip.status)
                ? 'Preparing preview'
                : getStatusText(clip.status)}
          </small>
        </div>
      )}

      {thumbnail && (
        <span
          style={{
            position: 'absolute',
            right: '9px',
            bottom: '9px',
            padding: '4px 8px',
            borderRadius: '6px',
            background: 'rgba(0,0,0,0.75)',
            color: '#fff',
            fontSize: '11px',
          }}
        >
          {clip.duration
            ? `${Number(clip.duration).toFixed(1)} sec`
            : 'VIDEO'}
        </span>
      )}
    </div>
  )
}

function ProcessingWorkspace() {
  const { projectId } = useParams()
  const generationStarted = useRef(false)
  const workspaceLoadInFlight = useRef(false)

  const [project, setProject] = useState(null)
  const [jobs, setJobs] = useState([])
  const [clips, setClips] = useState([])
  const [expandedClipId, setExpandedClipId] = useState(null)

  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')
  const [generationError, setGenerationError] = useState('')
  const [lastUpdated, setLastUpdated] = useState(null)

  const handleClipUpdated = useCallback((updatedClip) => {
    setClips((currentClips) =>
      currentClips.map((clip) =>
        clip.id === updatedClip.id ? updatedClip : clip
      )
    )
  }, [])

  const handleClipDeleted = useCallback((deletedClipId) => {
    setClips((currentClips) =>
      currentClips.filter(
        (clip) => Number(clip.id) !== Number(deletedClipId)
      )
    )

    setExpandedClipId((currentId) =>
      Number(currentId) === Number(deletedClipId) ? null : currentId
    )
  }, [])

  const loadWorkspace = useCallback(async (showLoader = false) => {
    if (workspaceLoadInFlight.current) return

    workspaceLoadInFlight.current = true

    if (showLoader) setRefreshing(true)

    try {
      const [projectResult, jobsResult, clipsResult] = await Promise.all([
        getProject(projectId),
        getProcessingJobs(projectId),
        getGeneratedClips(projectId),
      ])

      const currentProject = projectResult?.project || projectResult

      const allJobs = Array.isArray(jobsResult)
        ? jobsResult
        : jobsResult?.items || jobsResult?.jobs || []

      const projectJobs = allJobs
        .filter((job) => String(job.project_id) === String(projectId))
        .sort((a, b) => {
          const aDate = new Date(a.created_at || 0).getTime()
          const bDate = new Date(b.created_at || 0).getTime()
          return aDate - bDate
        })

      const projectClips = Array.isArray(clipsResult)
        ? clipsResult
        : clipsResult?.items || clipsResult?.clips || []

      setProject(currentProject)
      setJobs(projectJobs)
      setClips(projectClips)
      setError('')
      setLastUpdated(new Date())

      const generationJobs = projectJobs.filter(
        (job) => job.job_type === 'generation'
      )

      const transcriptionJobs = projectJobs.filter(
        (job) => job.job_type === 'transcription'
      )

      const latestTranscription =
        transcriptionJobs[transcriptionJobs.length - 1]

      const downloadJobs = projectJobs.filter(
        (job) => job.job_type === 'download'
      )

      const latestDownload = downloadJobs[downloadJobs.length - 1]

      const sourceReady =
        currentProject?.source_path &&
        (!latestDownload || isCompleted(latestDownload.status))

      const analysisReady =
        latestTranscription &&
        isCompleted(latestTranscription.status)

      const analysisFailed =
        latestTranscription &&
        isFailed(latestTranscription.status)

      if (
        sourceReady &&
        analysisReady &&
        generationJobs.length === 0 &&
        !generationStarted.current
      ) {
        generationStarted.current = true
        setGenerationError('')

        try {
          await generateProjectClips(projectId)
        } catch (generationRequestError) {
          setGenerationError(
            generationRequestError.message ||
              'Could not start clip generation.'
          )
        }
      }

      if (analysisFailed && generationJobs.length === 0) {
        setGenerationError(
          latestTranscription.error_message ||
            'AI video analysis could not be completed.'
        )
      }
    } catch (loadError) {
      setError(loadError.message || 'Unable to load this project.')
    } finally {
      workspaceLoadInFlight.current = false
      setLoading(false)
      setRefreshing(false)
    }
  }, [projectId])

  useEffect(() => {
    generationStarted.current = false
    setProject(null)
    setJobs([])
    setClips([])
    setExpandedClipId(null)
    setLoading(true)
    setError('')
    setGenerationError('')

    let cancelled = false
    let timeoutId = null

    const refreshSequentially = async () => {
      await loadWorkspace()

      if (!cancelled) {
        timeoutId = setTimeout(refreshSequentially, 2500)
      }
    }

    refreshSequentially()

    return () => {
      cancelled = true

      if (timeoutId !== null) {
        clearTimeout(timeoutId)
      }
    }
  }, [loadWorkspace])

  const downloadJob = [...jobs]
    .reverse()
    .find((job) => job.job_type === 'download')

  const transcriptionJob = [...jobs]
    .reverse()
    .find((job) => job.job_type === 'transcription')

  const generationJob = [...jobs]
    .reverse()
    .find((job) => job.job_type === 'generation')

  const allComplete =
    Boolean(generationJob && isCompleted(generationJob.status))

  const overallFailed =
    jobs.some((job) => isFailed(job.status)) ||
    Boolean(generationError)

  const stages = [
    {
      key: 'download',
      title: 'Source video',
      description: downloadJob
        ? getStatusText(downloadJob.status)
        : project?.source_path
          ? 'Video uploaded and ready'
          : 'Waiting for source video',
      job: downloadJob,
      complete: downloadJob
        ? isCompleted(downloadJob.status)
        : Boolean(project?.source_path),
      skipped: !downloadJob && Boolean(project?.source_path),
    },
    {
      key: 'analysis',
      title: 'AI video analysis',
      description: transcriptionJob
        ? getStatusText(transcriptionJob.status)
        : 'Waiting for source video',
      job: transcriptionJob,
      complete: isCompleted(transcriptionJob?.status),
    },
    {
      key: 'generation',
      title: 'Finding and rendering clips',
      description: generationJob
        ? getStatusText(generationJob.status)
        : generationError || 'Waiting for AI analysis',
      job: generationJob,
      complete: isCompleted(generationJob?.status),
    },
  ]

  const activeStage = stages.find(
    (stage) => stage.job && isActive(stage.job.status)
  )

  const toggleClip = (clipId) => {
    setExpandedClipId((current) =>
      current === clipId ? null : clipId
    )
  }

  if (loading && !project) {
    return (
      <div className="processing-workspace">
        <div className="pw-loading">
          <LoaderCircle className="pw-spin" size={30} />
          <p>Opening your processing workspace...</p>
        </div>
      </div>
    )
  }

  if (error && !project) {
    return (
      <div className="processing-workspace">
        <div className="pw-error-panel">
          <XCircle size={30} />
          <h2>Unable to open workspace</h2>
          <p>{error}</p>
          <button onClick={() => loadWorkspace(true)}>
            <RefreshCw size={16} />
            Try again
          </button>
          <Link to="/projects">Back to My Projects</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="processing-workspace">
      <header className="pw-header">
        <div>
          <Link to="/projects" className="pw-back-link">
            <ArrowLeft size={16} />
            My Projects
          </Link>

          <span className="pw-eyebrow">PROJECT WORKSPACE</span>
          <h1>{project?.name || `Project ${projectId}`}</h1>
          <p>Track processing and watch your clips appear below.</p>
        </div>

        <button
          className="pw-refresh-button"
          onClick={() => loadWorkspace(true)}
          disabled={refreshing}
        >
          <RefreshCw
            size={16}
            className={refreshing ? 'pw-spin' : ''}
          />
          Refresh
        </button>
      </header>

      <section className="pw-progress-panel">
        <div className="pw-panel-heading">
          <div>
            <span className="pw-eyebrow">LIVE PROGRESS</span>
            <h2>
              {allComplete
                ? 'Your clips are ready'
                : overallFailed
                  ? 'Processing needs attention'
                  : 'Creating your clips'}
            </h2>
            <p>
              {allComplete
                ? 'All available clips have finished rendering.'
                : overallFailed
                  ? 'A processing step could not be completed.'
                  : activeStage
                    ? activeStage.title
                    : 'Waiting for the next processing step'}
            </p>
          </div>

          <div className="pw-live-indicator">
            <span
              className={
                allComplete
                  ? 'complete'
                  : overallFailed
                    ? 'failed'
                    : ''
              }
            />
            {allComplete
              ? 'Completed'
              : overallFailed
                ? 'Attention'
                : 'Live'}
          </div>
        </div>

        <div className="pw-timeline">
          {stages.map((stage, index) => {
            const failed = stage.job && isFailed(stage.job.status)
            const active = stage.job && isActive(stage.job.status)
            const progress = stage.job ? getProgress(stage.job) : null

            return (
              <div className="pw-stage" key={stage.key}>
                <div className="pw-stage-marker">
                  {stage.complete ? (
                    <CheckCircle2 className="success" size={23} />
                  ) : failed ? (
                    <XCircle className="failed" size={23} />
                  ) : active ? (
                    <LoaderCircle className="active pw-spin" size={23} />
                  ) : (
                    <Circle className="waiting" size={23} />
                  )}

                  {index !== stages.length - 1 && (
                    <span
                      className={`pw-stage-line ${
                        stage.complete ? 'done' : ''
                      }`}
                    />
                  )}
                </div>

                <div className="pw-stage-content">
                  <div className="pw-stage-title-row">
                    <strong>{stage.title}</strong>
                    <span>
                      {stage.complete
                        ? 'Done'
                        : failed
                          ? 'Failed'
                          : active
                            ? 'Processing'
                            : stage.skipped
                              ? 'Ready'
                              : 'Waiting'}
                    </span>
                  </div>

                  <p>{stage.description}</p>

                  {stage.job && active && (
                    <div className="pw-progress-track">
                      <div
                        className={`pw-progress-fill ${
                          progress === null
                            ? 'pw-progress-indeterminate'
                            : ''
                        }`}
                        style={
                          progress === null
                            ? undefined
                            : { width: `${progress}%` }
                        }
                      />
                    </div>
                  )}

                  {stage.job && active && (
                    <small>
                      {progress === null
                        ? 'Processingâ€¦'
                        : `${progress}% complete`}
                    </small>
                  )}

                  {failed && (
                    <p className="pw-stage-error">
                      {stage.job.error_message || 'This step failed.'}
                    </p>
                  )}
                </div>
              </div>
            )
          })}
        </div>

        {generationError && (
          <div className="pw-inline-error">
            <XCircle size={17} />
            {generationError}
          </div>
        )}

        <div className="pw-progress-footer">
          <span>
            <Clock3 size={14} />
            {lastUpdated
              ? `Updated ${lastUpdated.toLocaleTimeString()}`
              : 'Updating status'}
          </span>

          <span>
            {clips.length} clip{clips.length === 1 ? '' : 's'} created
          </span>
        </div>
      </section>

      {project?.source_path && (
        <section className="pw-source-section">
          <div className="pw-section-heading">
            <div>
              <span className="pw-eyebrow">ORIGINAL VIDEO</span>
              <h2>Source video</h2>
            </div>
            <StatusBadge status={project.status} />
          </div>

          <video
            className="pw-source-video"
            src={getProjectSourceVideoUrl(projectId)}
            controls
            preload="metadata"
          />
        </section>
      )}

      <section className="pw-clips-section">
        <div className="pw-section-heading">
          <div>
            <span className="pw-eyebrow">YOUR RESULTS</span>
            <h2>Generated clips</h2>
            <p>
              Open any clip card to watch and edit it without leaving
              this workspace.
            </p>
          </div>

          <span className="pw-clip-count">
            {clips.length} clips
          </span>
        </div>

        {clips.length === 0 ? (
          <div className="pw-empty-clips">
            <div className="pw-empty-icon">
              <Film size={28} />
            </div>

            <h3>Clips will appear here</h3>
            <p>
              Your finished clips will show up here automatically as
              they are generated.
            </p>

            {!allComplete && (
              <div className="pw-waiting-note">
                <LoaderCircle className="pw-spin" size={15} />
                Processing in progress
              </div>
            )}
          </div>
        ) : (
          <div className="pw-clip-grid">
            {clips.map((clip, index) => {
              const expanded = expandedClipId === clip.id

              return (
                <article
                  className={`pw-clip-card ${
                    expanded ? 'pw-clip-card-expanded' : ''
                  }`}
                  key={clip.id}
                >
                  {!expanded && (
                    <ClipThumbnail clip={clip} />
                  )}

                  <div className="pw-clip-details">
                    <div className="pw-clip-title-row">
                      <div className="pw-clip-title-content">
                        <span className="pw-clip-number">
                          CLIP #{index + 1}
                        </span>
                        <h3>
                          {clip.title || `Clip ${index + 1}`}
                        </h3>
                      </div>

                      <StatusBadge status={clip.status} />
                    </div>

                    {clip.description && (
                      <p>{clip.description}</p>
                    )}

                    <div className="pw-clip-meta">
                      <span>
                        {clip.duration
                          ? `${Number(clip.duration).toFixed(1)} sec`
                          : 'Video clip'}
                      </span>

                      {clip.start_time != null &&
                        clip.end_time != null && (
                          <span>
                            {Number(clip.start_time).toFixed(1)}s
                            {' â€“ '}
                            {Number(clip.end_time).toFixed(1)}s
                          </span>
                        )}

                      <span>{formatDate(clip.created_at)}</span>
                    </div>

                    <button
                      type="button"
                      className="pw-clip-open"
                      onClick={() => toggleClip(clip.id)}
                      aria-expanded={expanded}
                    >
                      {expanded ? (
                        <>
                          <ChevronUp size={17} />
                          Close Preview & Editor
                        </>
                      ) : (
                        <>
                          <Pencil size={17} />
                          Preview & Edit
                          <ChevronDown size={17} />
                        </>
                      )}
                    </button>
                  </div>

                  {expanded && (
                    <div className="pw-clip-expanded-content">
                      {isCompleted(clip.status) ? (
                        <ClipPlayerEditor
                          clip={clip}
                          clipNumber={index + 1}
                          projectId={Number(projectId)}
                          onClipUpdated={handleClipUpdated}
                          onClipDeleted={handleClipDeleted}
onClose={() => setExpandedClipId(null)}

                        />
                      ) : (
                        <div className="pw-clip-unavailable">
                          <LoaderCircle
                            size={22}
                            className="pw-spin"
                          />
                          <span>
                            This clip is not ready for editing yet.
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                </article>
              )
            })}
          </div>
        )}
      </section>

      <footer className="pw-bottom-actions">
        <Link to={`/projects/${projectId}`}>
          <ArrowLeft size={16} />
          Project workspace
        </Link>
        <Link to="/projects">My Projects</Link>
      </footer>
    </div>
  )
}

export default ProcessingWorkspace
