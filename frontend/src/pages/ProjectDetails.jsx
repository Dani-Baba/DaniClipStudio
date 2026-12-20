
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import {
  ArrowLeft, CalendarDays, Clock3, FileVideo, FolderOpen, Globe,
  HardDrive, Pencil, RefreshCw, Settings2, Trash2, AlertCircle,
  ShieldCheck, Play, FileText, Activity, CheckCircle2, LoaderCircle,
  Download, Languages, Cpu, Timer, Copy, Check, Film, ChevronDown,
} from 'lucide-react'

import {
  deleteProject,
  getProject,
  getProjectSourceVideoUrl,
  getProcessingJobs,
  getProjectTranscripts,
  getOriginalTranscript,
  getGeneratedClips,
  getGeneratedClipVideoUrl,
} from '../services/api'

import StatusBadge from '../components/StatusBadge'
import ClipPlayerEditor from '../components/ClipPlayerEditor'
import '../components/ClipPlayerEditor.css'
import formatDate from '../utils/formatDate'
import './ProjectDetails.css'

const ACTIVE_STATUSES = ['queued', 'processing', 'cancelling']

function getSourceLabel(source) {
  if (!source) return 'Unknown source'
  return source.charAt(0).toUpperCase() + source.slice(1)
}

function formatDuration(seconds) {
  if (!Number.isFinite(Number(seconds)) || Number(seconds) <= 0) {
    return 'Unknown'
  }

  const total = Math.floor(Number(seconds))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const remainingSeconds = total % 60

  if (hours > 0) return `${hours}h ${minutes}m ${remainingSeconds}s`
  return `${minutes}m ${remainingSeconds}s`
}

function formatJobType(type) {
  const labels = {
    download: 'Source video download',
    transcription: 'Audio transcription',
    clip_generation: 'AI clip generation',
    clip_rerender: 'Individual clip re-render',
  }

  return labels[type] || getSourceLabel(type)
}

function formatStatus(status) {
  if (!status) return 'Unknown'
  return status.replace(/_/g, ' ')
}

function getProjectProcessingStatus(jobs, transcripts, fallback) {
  const activeJob = jobs.find((job) =>
    ACTIVE_STATUSES.includes(job.status)
  )

  if (activeJob) return activeJob.status

  const failedJob = jobs.find((job) =>
    ['failed', 'interrupted'].includes(job.status)
  )

  if (failedJob) return failedJob.status

  if (transcripts.some((item) => item.status === 'completed')) {
    return 'completed'
  }

  if (jobs.some((job) =>
    job.job_type === 'download' && job.status === 'completed'
  )) {
    return 'downloaded'
  }

  const cancelledJob = jobs.find((job) => job.status === 'cancelled')
  if (cancelledJob) return 'cancelled'

  return fallback || 'created'
}

/* Generates a real thumbnail from the individual clip video. */
function ClipThumbnail({ clip }) {
  const [thumbnail, setThumbnail] = useState('')
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    let captured = false
    let video = null
    let timeoutId = null

    const cleanup = () => {
      if (!video) return

      video.pause()
      video.removeAttribute('src')
      video.load()
      video = null
    }

    const fail = () => {
      if (!active || captured) return

      setFailed(true)
      setLoading(false)
      cleanup()
    }

    const captureFrame = () => {
      if (
        !active ||
        captured ||
        !video ||
        video.readyState < 2 ||
        !video.videoWidth ||
        !video.videoHeight
      ) {
        return
      }

      captured = true

      try {
        const canvas = document.createElement('canvas')
        canvas.width = video.videoWidth
        canvas.height = video.videoHeight

        const context = canvas.getContext('2d')

        if (!context) {
          captured = false
          fail()
          return
        }

        context.drawImage(video, 0, 0, canvas.width, canvas.height)

        const image = canvas.toDataURL('image/jpeg', 0.85)

        if (active && image && image.length > 1000) {
          setThumbnail(image)
          setFailed(false)
          setLoading(false)
        } else {
          captured = false
          fail()
        }
      } catch (error) {
        console.error('Thumbnail capture failed:', error)
        captured = false
        fail()
      } finally {
        cleanup()
      }
    }

    const handleMetadata = () => {
      if (!video) return

      const duration = Number(video.duration) || 0
      const targetTime = duration > 1
        ? Math.min(1, duration * 0.1)
        : 0

      if (targetTime === 0) {
        if (video.readyState >= 2) {
          captureFrame()
        }
        return
      }

      try {
        video.currentTime = targetTime
      } catch {
        if (video.readyState >= 2) {
          captureFrame()
        }
      }
    }

    const handleSeeked = () => {
      captureFrame()
    }

    const handleLoadedData = () => {
      if (!video) return

      if (
        video.currentTime === 0 &&
        (!Number.isFinite(video.duration) || video.duration <= 1)
      ) {
        captureFrame()
      }
    }

    const handleError = () => {
      fail()
    }

    setThumbnail('')
    setLoading(true)
    setFailed(false)

    try {
      video = document.createElement('video')
      video.preload = 'auto'
      video.muted = true
      video.playsInline = true
      video.crossOrigin = 'anonymous'

      video.addEventListener('loadedmetadata', handleMetadata)
      video.addEventListener('seeked', handleSeeked)
      video.addEventListener('loadeddata', handleLoadedData)
      video.addEventListener('error', handleError)

      video.src = getGeneratedClipVideoUrl(clip.id)
      video.load()

      timeoutId = window.setTimeout(() => {
        fail()
      }, 15000)
    } catch (error) {
      console.error('Could not initialize thumbnail video:', error)
      fail()
    }

    return () => {
      active = false

      if (timeoutId) {
        window.clearTimeout(timeoutId)
      }

      if (video) {
        video.removeEventListener('loadedmetadata', handleMetadata)
        video.removeEventListener('seeked', handleSeeked)
        video.removeEventListener('loadeddata', handleLoadedData)
        video.removeEventListener('error', handleError)
      }

      cleanup()
    }
  }, [clip.id, clip.file_path])

  return (
    <div
      style={{
        width: '100%',
        aspectRatio: '16 / 9',
        background: '#100e19',
        borderRadius: 12,
        overflow: 'hidden',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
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
          }}
        />
      ) : loading ? (
        <div style={{ display: 'flex', alignItems: 'center', gap: 9, color: '#aaa2bd' }}>
          <LoaderCircle size={21} className="cpe-spin" />
          <span style={{ fontSize: 12 }}>Creating preview...</span>
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#aaa2bd' }}>
          <Film size={25} />
          <span style={{ fontSize: 12 }}>
            {failed ? 'Preview unavailable' : 'Preview'}
          </span>
        </div>
      )}

      <span
        style={{
          position: 'absolute',
          right: 9,
          bottom: 9,
          padding: '4px 8px',
          borderRadius: 6,
          background: 'rgba(0,0,0,0.78)',
          color: '#fff',
          fontSize: 11,
          fontWeight: 700,
        }}
      >
        {formatDuration(clip.duration)}
      </span>
    </div>
  )
}

export default function ProjectDetails() {
  const { projectId } = useParams()
  const navigate = useNavigate()

  const [project, setProject] = useState(null)
  const [jobs, setJobs] = useState([])
  const [transcripts, setTranscripts] = useState([])
  const [transcript, setTranscript] = useState(null)
  const [clips, setClips] = useState([])
  const [expandedClipId, setExpandedClipId] = useState(null)

  const [loading, setLoading] = useState(true)
  const [contentLoading, setContentLoading] = useState(true)
  const [clipsLoading, setClipsLoading] = useState(true)
  const [error, setError] = useState('')
  const [contentError, setContentError] = useState('')

  const [deleting, setDeleting] = useState(false)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [deleteError, setDeleteError] = useState('')
  const [copied, setCopied] = useState(false)

  const loadProject = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const data = await getProject(projectId)
      setProject(data)
    } catch (err) {
      setError(err.message || 'Could not load project details.')
    } finally {
      setLoading(false)
    }
  }, [projectId])

  const loadWorkspaceData = useCallback(async () => {
    setContentError('')

    try {
      const [allJobs, projectTranscripts, projectClips] = await Promise.all([
        getProcessingJobs(),
        getProjectTranscripts(projectId),
        getGeneratedClips(projectId),
      ])

      const projectJobs = (Array.isArray(allJobs) ? allJobs : [])
        .filter((job) => Number(job.project_id) === Number(projectId))
        .sort((a, b) => Number(b.id) - Number(a.id))

      const availableTranscripts = Array.isArray(projectTranscripts)
        ? projectTranscripts
        : []

      const availableClips = Array.isArray(projectClips)
        ? projectClips
        : []

      setJobs(projectJobs)
      setTranscripts(availableTranscripts)

      setClips(
        availableClips.filter((clip) =>
          ['completed', 'complete', 'ready'].includes(
            String(clip.status || '').toLowerCase()
          )
        )
      )

      if (availableTranscripts.length > 0) {
        const fullTranscript = await getOriginalTranscript(
          availableTranscripts[0].id
        )
        setTranscript(fullTranscript)
      } else {
        setTranscript(null)
      }
    } catch (err) {
      setContentError(err.message || 'Could not load workspace information.')
    } finally {
      setContentLoading(false)
      setClipsLoading(false)
    }
  }, [projectId])

  useEffect(() => {
    loadProject()
    loadWorkspaceData()
  }, [loadProject, loadWorkspaceData])

  const hasActiveJobs = jobs.some((job) =>
    ACTIVE_STATUSES.includes(job.status)
  )

  useEffect(() => {
    if (!hasActiveJobs) return undefined

    const interval = window.setInterval(() => {
      loadWorkspaceData()
    }, 3000)

    return () => window.clearInterval(interval)
  }, [hasActiveJobs, loadWorkspaceData])

  const handleClipUpdated = useCallback((updatedClip) => {
    setClips((current) =>
      current.map((clip) =>
        Number(clip.id) === Number(updatedClip.id)
          ? { ...clip, ...updatedClip }
          : clip
      )
    )
  }, [])

  // Remove the deleted clip from this project's workspace immediately.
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

  async function handleDeleteProject() {
    setDeleting(true)
    setDeleteError('')

    try {
      await deleteProject(projectId)
      navigate('/projects', { replace: true })
    } catch (err) {
      setDeleteError(err.message || 'Could not delete this project.')
      setDeleting(false)
    }
  }

  async function handleCopyTranscript() {
    if (!transcript?.full_text) return

    try {
      await navigator.clipboard.writeText(transcript.full_text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      setContentError('Could not copy transcript to clipboard.')
    }
  }

  const isYoutube = project?.source_type === 'youtube'

  const projectJobs = useMemo(() => jobs, [jobs])

  const displayStatus = getProjectProcessingStatus(
    jobs,
    transcripts,
    project?.status
  )

  const wordCount = transcript?.full_text
    ? transcript.full_text.trim().split(/\s+/).filter(Boolean).length
    : 0

  const hasSourceVideo = Boolean(project?.source_path)

  if (loading) {
    return (
      <main className="project-details-page">
        <div className="project-details-state">
          <div className="details-loading-spinner" />
          <strong>Loading project details...</strong>
          <span>Fetching your project information</span>
        </div>
      </main>
    )
  }

  if (error || !project) {
    return (
      <main className="project-details-page">
        <Link to="/projects" className="details-back-link">
          <ArrowLeft size={17} />
          Back to My Projects
        </Link>

        <div className="details-error-panel">
          <AlertCircle size={30} />
          <h2>Unable to open project</h2>
          <p>{error || 'Project not found.'}</p>
          <button type="button" onClick={loadProject}>
            <RefreshCw size={15} />
            Try Again
          </button>
        </div>
      </main>
    )
  }

  return (
    <main className="project-details-page">
      <Link to="/projects" className="details-back-link">
        <ArrowLeft size={17} />
        Back to My Projects
      </Link>

      <section className="details-hero">
        <div className="details-hero-content">
          <div className="details-eyebrow">
            <span />
            PROJECT WORKSPACE
          </div>

          <h1>{project.name || `Project ${project.id}`}</h1>

          <p>
            Manage your source video, generated clips, original transcript
            and generation preferences.
          </p>

          <div className="details-hero-meta">
            <span>PROJECT #{project.id}</span>
            <StatusBadge status={displayStatus} />
          </div>
        </div>

        <div className={`details-hero-art ${isYoutube ? 'youtube' : 'local'}`}>
          {isYoutube ? (
            <Globe size={48} strokeWidth={1.5} />
          ) : (
            <FileVideo size={48} strokeWidth={1.5} />
          )}
          <span>{getSourceLabel(project.source_type)}</span>
        </div>
      </section>

      <section className="details-action-grid">
        <Link to={`/projects/${project.id}/edit`} className="details-action-card">
          <span className="details-action-icon edit"><Pencil size={19} /></span>
          <span>
            <strong>Edit Project</strong>
            <small>Change project name and description</small>
          </span>
        </Link>

        <Link to={`/projects/${project.id}/settings`} className="details-action-card">
          <span className="details-action-icon settings"><Settings2 size={20} /></span>
          <span>
            <strong>Generation Settings</strong>
            <small>Configure your clip generation preferences</small>
          </span>
        </Link>

        <button
          type="button"
          className="details-action-card delete"
          onClick={() => {
            setDeleteError('')
            setShowDeleteConfirm(true)
          }}
        >
          <span className="details-action-icon danger"><Trash2 size={19} /></span>
          <span>
            <strong>Delete Project</strong>
            <small>Remove project and all related files permanently</small>
          </span>
        </button>
      </section>

      {/* Original source video */}
      <section className="workspace-panel">
        <div className="workspace-section-heading">
          <div>
            <span>ORIGINAL SOURCE</span>
            <h2><Play size={21} /> Source Video Preview</h2>
          </div>
          <span className="workspace-section-tag">
            {hasSourceVideo ? 'SOURCE AVAILABLE' : 'NO VIDEO'}
          </span>
        </div>

        {hasSourceVideo ? (
          <div className="source-video-container">
            <video
              className="source-video-player"
              controls
              preload="metadata"
              playsInline
              src={getProjectSourceVideoUrl(project.id)}
            >
              Your browser does not support HTML video playback.
            </video>
            <div className="source-video-caption">
              <ShieldCheck size={15} />
              Original source file · Local playback · No re-encoding
            </div>
          </div>
        ) : (
          <div className="workspace-empty-state">
            <FileVideo size={34} />
            <strong>Source video is not available yet</strong>
            <p>
              Once a source video has been downloaded or uploaded,
              its preview will appear here.
            </p>
          </div>
        )}
      </section>

      {/* Generated clips for THIS project only */}
      <section className="workspace-panel">
        <div className="workspace-section-heading">
          <div>
            <span>GENERATED OUTPUT</span>
            <h2><Film size={21} /> Generated Clips</h2>
            <p style={{ marginTop: 6, color: '#aaa2bd', fontSize: 13 }}>
              Clips created from Project #{project.id}
            </p>
          </div>

          <button
            type="button"
            className="workspace-refresh-button"
            onClick={loadWorkspaceData}
            title="Refresh generated clips"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {clipsLoading ? (
          <div className="workspace-loading">
            <LoaderCircle size={20} className="cpe-spin" />
            Loading generated clips...
          </div>
        ) : clips.length > 0 ? (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 270px), 1fr))',
              gap: 18,
              alignItems: 'start',
            }}
          >
            {clips.map((clip, index) => {
              const expanded = Number(expandedClipId) === Number(clip.id)

              return (
                <article
                  key={clip.id}
                  style={{
                    minWidth: 0,
                    alignSelf: 'start',
                    border: '1px solid rgba(160, 130, 220, 0.2)',
                    borderRadius: 14,
                    padding: 13,
                    background: 'rgba(22, 18, 34, 0.72)',
                  }}
                >
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedClipId(expanded ? null : clip.id)
                    }
                    aria-expanded={expanded}
                    style={{
                      display: 'block',
                      width: '100%',
                      padding: 0,
                      border: 0,
                      background: 'transparent',
                      color: 'inherit',
                      textAlign: 'left',
                      cursor: 'pointer',
                    }}
                  >
                    {!expanded && <ClipThumbnail clip={clip} />}

                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 10,
                        marginTop: expanded ? 0 : 12,
                      }}
                    >
                      <strong style={{ fontSize: 14, lineHeight: 1.5 }}>
                        {clip.title || `Generated Clip #${index + 1}`}
                      </strong>
                      <ChevronDown
                        size={18}
                        style={{
                          flexShrink: 0,
                          transform: expanded ? 'rotate(180deg)' : 'none',
                          transition: 'transform 160ms ease',
                        }}
                      />
                    </div>

                    <div
                      style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        gap: 8,
                        marginTop: 8,
                        fontSize: 11,
                        color: '#aaa2bd',
                      }}
                    >
                      <span>CLIP #{index + 1}</span>
                      <span>·</span>
                      <span>{formatDuration(clip.duration)}</span>
                      <span>·</span>
                      <span>{formatStatus(clip.status)}</span>
                    </div>

                    {clip.description && !expanded && (
                      <p
                        style={{
                          margin: '9px 0 0',
                          fontSize: 12,
                          lineHeight: 1.5,
                          color: '#aaa2bd',
                        }}
                      >
                        {clip.description}
                      </p>
                    )}
                  </button>

                  {expanded && (
                    <div style={{ marginTop: 14, width: '100%' }}>
                      <ClipPlayerEditor
                        clip={clip}
                        clipNumber={index + 1}
                        projectId={project.id}
                        onClipUpdated={handleClipUpdated}
                        onClipDeleted={handleClipDeleted}
			onClose={() => setExpandedClipId(null)}
                      />
                    </div>
                  )}
                </article>
              )
            })}
          </div>
        ) : (
          <div className="workspace-empty-state compact">
            <Film size={30} />
            <strong>No generated clips in this project yet</strong>
            <p>
              When clips are generated from this project's source video,
              they will appear here automatically.
            </p>
          </div>
        )}
      </section>

      {/* Processing activity */}
      <section className="workspace-panel">
        <div className="workspace-section-heading">
          <div>
            <span>PROJECT PIPELINE</span>
            <h2><Activity size={21} /> Processing Activity</h2>
          </div>

          <button
            type="button"
            className="workspace-refresh-button"
            onClick={loadWorkspaceData}
            title="Refresh processing activity"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {contentError && (
          <div className="workspace-inline-error">
            <AlertCircle size={16} />
            {contentError}
          </div>
        )}

        {contentLoading ? (
          <div className="workspace-loading">
            <LoaderCircle size={20} />
            Loading processing activity...
          </div>
        ) : projectJobs.length > 0 ? (
          <div className="processing-job-list">
            {projectJobs.map((job) => {
              const active = ACTIVE_STATUSES.includes(job.status)
              const failed = ['failed', 'interrupted'].includes(job.status)
              const completed = job.status === 'completed'

              return (
                <article className="processing-job-card" key={job.id}>
                  <div className={`processing-job-icon ${completed ? 'success' : failed ? 'failed' : active ? 'active' : ''}`}>
                    {completed ? (
                      <CheckCircle2 size={19} />
                    ) : failed ? (
                      <AlertCircle size={19} />
                    ) : active ? (
                      <LoaderCircle size={19} />
                    ) : (
                      <Download size={19} />
                    )}
                  </div>

                  <div className="processing-job-content">
                    <div className="processing-job-title-row">
                      <strong>{formatJobType(job.job_type)}</strong>
                      <span className={`processing-status ${completed ? 'success' : failed ? 'failed' : active ? 'active' : ''}`}>
                        {formatStatus(job.status)}
                      </span>
                    </div>

                    <div className="processing-job-meta">
                      <span>JOB #{job.id}</span>
                      <span>{formatDate(job.created_at)}</span>
                      {job.download_quality && job.job_type === 'download' && (
                        <span>{job.download_quality} maximum</span>
                      )}
                    </div>

                    {(active || completed) && (
                      <div
                        className="processing-progress-track"
                        role="progressbar"
                        aria-valuenow={Number(job.progress) || 0}
                        aria-valuemin="0"
                        aria-valuemax="100"
                      >
                        <div
                          className={`processing-progress-fill ${completed ? 'completed' : ''}`}
                          style={{
                            width: `${Math.min(100, Math.max(0, Number(job.progress) || 0))}%`,
                          }}
                        />
                      </div>
                    )}

                    {job.error_message && (
                      <p className="processing-job-error">{job.error_message}</p>
                    )}
                  </div>
                </article>
              )
            })}
          </div>
        ) : (
          <div className="workspace-empty-state compact">
            <Activity size={29} />
            <strong>No processing activity yet</strong>
            <p>Download and transcription jobs will appear here.</p>
          </div>
        )}
      </section>

      {/* Original transcript */}
      <section className="workspace-panel">
        <div className="workspace-section-heading">
          <div>
            <span>ASR OUTPUT</span>
            <h2><FileText size={21} /> Original Transcript</h2>
          </div>

          {transcript && (
            <span className="workspace-section-tag success">
              <CheckCircle2 size={13} />
              {formatStatus(transcript.status)}
            </span>
          )}
        </div>

        {transcript ? (
          <>
            <div className="transcript-metrics">
              <article>
                <FileText size={18} />
                <span>
                  <strong>{wordCount.toLocaleString()}</strong>
                  <small>Words</small>
                </span>
              </article>

              <article>
                <Timer size={18} />
                <span>
                  <strong>{formatDuration(transcript.audio_duration)}</strong>
                  <small>Audio duration</small>
                </span>
              </article>

              <article>
                <Languages size={18} />
                <span>
                  <strong>{String(transcript.language || 'en').toUpperCase()}</strong>
                  <small>Language</small>
                </span>
              </article>

              <article>
                <Cpu size={18} />
                <span>
                  <strong>{transcript.model_version || 'Unknown'}</strong>
                  <small>Model version</small>
                </span>
              </article>
            </div>

            <div className="transcript-model-info">
              <Cpu size={15} />
              <span>
                {transcript.engine || 'ASR'} · {transcript.model_name || 'Unknown model'}
              </span>
            </div>

            <div className="transcript-text-heading">
              <div>
                <strong>Recognized speech</strong>
                <small>Original ASR output · Read only</small>
              </div>

              <button
                type="button"
                className="workspace-copy-button"
                onClick={handleCopyTranscript}
                disabled={!transcript.full_text}
              >
                {copied ? <Check size={15} /> : <Copy size={15} />}
                {copied ? 'Copied' : 'Copy text'}
              </button>
            </div>

            <div className="transcript-text-content">
              {transcript.full_text || 'No transcript text was generated.'}
            </div>

            <div className="transcript-readonly-note">
              <ShieldCheck size={16} />
              This is your preserved original transcript. Caption edits
              will be stored separately and will never change this text.
            </div>
          </>
        ) : (
          <div className="workspace-empty-state">
            <FileText size={35} />
            <strong>Original transcript not available yet</strong>
            <p>
              The transcript will automatically appear here after
              the transcription job completes successfully.
            </p>
          </div>
        )}
      </section>

      {/* Project information */}
      <section className="details-information-panel">
        <div className="details-section-heading">
          <div>
            <span>PROJECT INFORMATION</span>
            <h2>Project overview</h2>
          </div>
          <FolderOpen size={23} />
        </div>

        <div className="details-information-grid">
          <article className="details-info-item">
            <span>PROJECT NAME</span>
            <strong>{project.name || 'Untitled project'}</strong>
          </article>

          <article className="details-info-item">
            <span>PROJECT ID</span>
            <strong>#{project.id}</strong>
          </article>

          <article className="details-info-item">
            <span>SOURCE TYPE</span>
            <strong>{getSourceLabel(project.source_type)}</strong>
          </article>

          <article className="details-info-item">
            <span>PROJECT STATUS</span>
            <strong>{getSourceLabel(displayStatus)}</strong>
          </article>

          <article className="details-info-item">
            <span>CREATED</span>
            <strong>
              <CalendarDays size={14} />
              {formatDate(project.created_at)}
            </strong>
          </article>

          <article className="details-info-item">
            <span>LAST UPDATED</span>
            <strong>
              <Clock3 size={14} />
              {formatDate(project.updated_at)}
            </strong>
          </article>
        </div>

        <div className="details-description">
          <span>DESCRIPTION</span>
          <p>{project.description || 'No project description added.'}</p>
        </div>

        <div className="details-source">
          <span>
            {isYoutube ? <Globe size={15} /> : <HardDrive size={15} />}
            SOURCE LOCATION
          </span>
          <p>
            {project.source_url || project.source_path || 'No source location available.'}
          </p>
        </div>
      </section>

      <div className="details-privacy-note">
        <ShieldCheck size={17} />
        Project information is managed locally by DaniClip Studio.
      </div>

      {/* Delete confirmation */}
      {showDeleteConfirm && (
        <div
          className="details-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !deleting) {
              setShowDeleteConfirm(false)
            }
          }}
        >
          <section
            className="details-confirm-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-project-title"
          >
            <div className="delete-modal-icon"><Trash2 size={25} /></div>

            <h2 id="delete-project-title">Delete this project?</h2>

            <p>
              You are about to permanently delete <strong>{project.name}</strong>
              and all of its associated data.
            </p>

            <div className="delete-warning">
              This will permanently delete the original source video,
              generated clips, thumbnails, transcripts, audio files,
              temporary files and all other project data from your PC.
              This action cannot be undone.
            </div>

            {deleteError && (
              <div className="delete-error-message">
                <AlertCircle size={16} />
                {deleteError}
              </div>
            )}

            <div className="delete-modal-actions">
              <button
                type="button"
                className="delete-cancel-button"
                disabled={deleting}
                onClick={() => setShowDeleteConfirm(false)}
              >
                Cancel
              </button>

              <button
                type="button"
                className="delete-confirm-button"
                disabled={deleting}
                onClick={handleDeleteProject}
              >
                {deleting ? 'Deleting...' : 'Delete Project'}
              </button>
            </div>
          </section>
        </div>
      )}
    </main>
  )
}
