import { useEffect, useRef, useState } from 'react'
import {
  Play,
  Pause,
  Maximize,
  Captions,
  RefreshCw,
  Save,
  Video,
  AlertCircle,
  CheckCircle2,
  Download,
  Trash2,
  X,
} from 'lucide-react'

import {
  getGeneratedClip,
  getGeneratedClipVideoUrl,
  getProcessingJob,
  getProjectGenerationSettings,
  rerenderGeneratedClip,
  deleteGeneratedClip,
} from '../services/api'

const ACTIVE_LAYOUT = 'blur_background'
const ACTIVE_CAPTION_STYLE = 'default'

const CAPTION_POSITIONS = [
  { value: 'top', label: 'Top' },
  { value: 'center', label: 'Center' },
  { value: 'bottom', label: 'Bottom' },
]

const CAPTION_ANIMATIONS = [
  {
    value: 'pop',
    label: 'Pop',
    description: 'Animated word-by-word captions',
  },
  {
    value: 'box',
    label: 'Box',
    description: 'Black box with multicolor animated words',
  },
]

const DEFAULT_CAPTION_CONFIG = {
  enabled: true,
  animation: 'pop',
  position: 'bottom',
  font_size: 58,
  primary_color: '#FFFFFF',
  highlight_color: '#FF7A00',
  outline_color: '#000000',
  outline_width: 3,
  background_enabled: true,
  background_preset: 'solid_black',
  background_color: '#000000',
  background_opacity: 100,
  border_enabled: false,
  border_color: '#FFFFFF',
  border_width: 2,
  corner_radius: 18,
  glow_enabled: false,
  glow_color: '#A855F7',
  glow_strength: 2,
}

const DEFAULT_RENDER_CONFIG = {
  version: 1,
  template_id: 'daniclip_default',
  layout: ACTIVE_LAYOUT,
  captions: DEFAULT_CAPTION_CONFIG,
  hook: {},
  camera: {},
  source_crop: null,
  game_crop: null,
}

function normalizeCaptionAnimation(value) {
  const animation = String(value || 'pop').toLowerCase()

  return animation === 'box' ? 'box' : 'pop'
}

function normalizeCaptionConfig(config) {
  const animation = normalizeCaptionAnimation(config?.animation)

  const normalized = {
    ...DEFAULT_CAPTION_CONFIG,
    ...config,
    animation,
  }

  if (animation === 'box') {
    return {
      ...normalized,
      background_enabled: true,
      background_preset: 'solid_black',
      background_color: '#000000',
      background_opacity: 100,
      border_enabled: false,
      glow_enabled: false,
    }
  }

  return normalized
}

function normalizeRenderConfig(config) {
  const source = config && typeof config === 'object' ? config : {}

  return {
    ...DEFAULT_RENDER_CONFIG,
    ...source,
    hook: source.hook && typeof source.hook === 'object' ? source.hook : {},
    camera:
      source.camera && typeof source.camera === 'object' ? source.camera : {},
    captions: normalizeCaptionConfig({
      ...DEFAULT_CAPTION_CONFIG,
      ...(source.captions && typeof source.captions === 'object'
        ? source.captions
        : {}),
    }),
  }
}

function extractProjectRenderConfig(response) {
  if (!response || typeof response !== 'object') return null

  const candidates = [
    response.render_config,
    response.data?.render_config,
    response.settings?.render_config,
    response.data?.settings?.render_config,
    response,
  ]

  return candidates.find(
    (candidate) =>
      candidate &&
      typeof candidate === 'object' &&
      candidate.captions &&
      typeof candidate.captions === 'object'
  ) || null
}

function parseSettings(clip) {
  try {
    const raw = clip?.render_settings_json

    if (!raw) return {}

    if (typeof raw === 'object') return raw

    return JSON.parse(raw)
  } catch {
    return {}
  }
}

function readRenderConfig(clip) {
  const settings = parseSettings(clip)

  if (settings.render_config && typeof settings.render_config === 'object') {
    return normalizeRenderConfig(settings.render_config)
  }

  return normalizeRenderConfig(DEFAULT_RENDER_CONFIG)
}

function readCaptionConfig(clip) {
  const settings = parseSettings(clip)
  const renderConfig = readRenderConfig(clip)
  const savedCaptions = renderConfig.captions || {}

  return normalizeCaptionConfig({
    ...DEFAULT_CAPTION_CONFIG,
    ...savedCaptions,
    enabled:
      clip?.captions_enabled ??
      savedCaptions.enabled ??
      settings.captions_enabled ??
      true,
    position:
      savedCaptions.position ||
      settings.caption_position ||
      'bottom',
    animation: savedCaptions.animation || 'pop',
  })
}

function readCaptionPosition(clip) {
  return readCaptionConfig(clip).position
}

function isActiveJob(status) {
  return ['queued', 'pending', 'processing'].includes(
    String(status || '').toLowerCase()
  )
}

export default function ClipPlayerEditor({
  clip: initialClip,
  projectId,
  clipNumber,
  onClipUpdated,
  onClipDeleted,
  onClose,
}) {
  const videoRef = useRef(null)
  const onClipUpdatedRef = useRef(onClipUpdated)
  const onClipDeletedRef = useRef(onClipDeleted)
  const activeClipIdRef = useRef(initialClip?.id)

  const [clip, setClip] = useState(initialClip)
  const [playing, setPlaying] = useState(false)
  const [captionsEnabled, setCaptionsEnabled] = useState(
    initialClip?.captions_enabled ?? true
  )
  const [captionPosition, setCaptionPosition] = useState(
    readCaptionPosition(initialClip)
  )
  const [captionConfig, setCaptionConfig] = useState(
    readCaptionConfig(initialClip)
  )
  const [projectRenderConfig, setProjectRenderConfig] = useState(() =>
    readRenderConfig(initialClip)
  )

  const [job, setJob] = useState(null)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [showDeleteConfirmation, setShowDeleteConfirmation] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [videoVersion, setVideoVersion] = useState(() => Date.now())

  useEffect(() => {
    onClipUpdatedRef.current = onClipUpdated
  }, [onClipUpdated])

  useEffect(() => {
    onClipDeletedRef.current = onClipDeleted
  }, [onClipDeleted])

  // Lock background scrolling while the editor popup is open.
  useEffect(() => {
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      document.body.style.overflow = previousOverflow
    }
  }, [])

  // Escape closes the editor, except while its delete confirmation is open.
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (
        event.key === 'Escape' &&
        !showDeleteConfirmation &&
        !deleting
      ) {
        onClose?.()
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [onClose, showDeleteConfirmation, deleting])

  useEffect(() => {
    if (Number(activeClipIdRef.current) === Number(initialClip?.id)) {
      return
    }

    activeClipIdRef.current = initialClip?.id
    setClip(initialClip)
    setCaptionsEnabled(initialClip?.captions_enabled ?? true)
    setCaptionPosition(readCaptionPosition(initialClip))
    setCaptionConfig(readCaptionConfig(initialClip))
    setProjectRenderConfig(readRenderConfig(initialClip))
    setJob(null)
    setSaving(false)
    setDeleting(false)
    setShowDeleteConfirmation(false)
    setError('')
    setSuccess('')
    setPlaying(false)
    setVideoVersion(Date.now())
  }, [initialClip])

  // Load the project's saved settings; clip-level render settings may be stale.
  useEffect(() => {
    if (!projectId) return undefined

    let active = true

    const loadProjectSettings = async () => {
      try {
        const response = await getProjectGenerationSettings(projectId)
        const savedConfig = extractProjectRenderConfig(response)

        if (!active || !savedConfig) return

        const normalizedConfig = normalizeRenderConfig(savedConfig)
        const savedCaptions = normalizedConfig.captions

        setProjectRenderConfig(normalizedConfig)
        setCaptionConfig(normalizeCaptionConfig(savedCaptions))
        setCaptionsEnabled(savedCaptions.enabled ?? true)
        setCaptionPosition(savedCaptions.position || 'bottom')
      } catch {
        // Older projects may not have a saved settings record. Keep the
        // clip/default fallback and let the backend resolver supply defaults.
      }
    }

    loadProjectSettings()

    return () => {
      active = false
    }
  }, [projectId, initialClip?.id])

  useEffect(() => {
    if (!job?.id || !isActiveJob(job.status)) {
      return undefined
    }

    let active = true
    let timer = null

    const scheduleNextPoll = () => {
      if (active) {
        timer = window.setTimeout(pollJob, 1500)
      }
    }

    const pollJob = async () => {
      try {
        const latestJob = await getProcessingJob(job.id)

        if (!active) return

        const status = String(latestJob?.status || '').toLowerCase()

        if (status === 'completed') {
          const updatedClip = await getGeneratedClip(clip.id)

          if (!active) return

          setClip(updatedClip)
          setCaptionsEnabled(updatedClip.captions_enabled ?? true)
          setCaptionPosition(readCaptionPosition(updatedClip))
          setCaptionConfig(readCaptionConfig(updatedClip))
          setProjectRenderConfig(readRenderConfig(updatedClip))
          setJob(latestJob)
          setVideoVersion(Date.now())
          setPlaying(false)
          setSuccess('Clip successfully re-rendered.')
          setError('')
          setSaving(false)
          onClipUpdatedRef.current?.(updatedClip)
          return
        }

        if (status === 'failed' || status === 'cancelled') {
          setJob(latestJob)
          setError(
            latestJob.error_message ||
              (status === 'cancelled'
                ? 'Clip re-render was cancelled.'
                : 'Clip re-render failed.')
          )
          setSaving(false)
          return
        }

        setJob(latestJob)
        scheduleNextPoll()
      } catch {
        if (!active) return
        setError('Connection interrupted. Checking render progress again...')
        scheduleNextPoll()
      }
    }

    timer = window.setTimeout(pollJob, 700)

    return () => {
      active = false
      if (timer) window.clearTimeout(timer)
    }
  }, [job?.id, job?.status, clip?.id])

  // Close delete confirmation with Escape and prevent background scrolling.
  useEffect(() => {
    if (!showDeleteConfirmation) return undefined

    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !deleting) {
        event.stopImmediatePropagation()
        setShowDeleteConfirmation(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown, true)

    return () => {
      window.removeEventListener('keydown', handleKeyDown, true)
    }
  }, [showDeleteConfirmation, deleting])

  const updateCaptionConfig = (key, value) => {
    setCaptionConfig((previous) =>
      normalizeCaptionConfig({
        ...previous,
        [key]: value,
      })
    )
  }

  const handleClose = () => {
    if (deleting) return

    if (videoRef.current) {
      videoRef.current.pause()
    }

    setPlaying(false)
    onClose?.()
  }

  const handlePlayPause = async () => {
    const video = videoRef.current
    if (!video) return

    if (video.paused) {
      try {
        await video.play()
      } catch {
        setError('Unable to play this video.')
      }
    } else {
      video.pause()
    }
  }

  const handleFullscreen = async () => {
    const video = videoRef.current
    const player = video?.closest('.cpe-player')
    if (!player) return

    try {
      if (document.fullscreenElement === player) {
        await document.exitFullscreen()
      } else {
        await player.requestFullscreen()
      }
    } catch {
      setError('Fullscreen is not available.')
    }
  }

  const finishAlreadyCompletedJob = async (createdJob) => {
    const updatedClip = await getGeneratedClip(clip.id)

    setClip(updatedClip)
    setCaptionsEnabled(updatedClip.captions_enabled ?? true)
    setCaptionPosition(readCaptionPosition(updatedClip))
    setCaptionConfig(readCaptionConfig(updatedClip))
    setProjectRenderConfig(readRenderConfig(updatedClip))
    setJob(createdJob)
    setVideoVersion(Date.now())
    setPlaying(false)
    setSuccess('Clip successfully re-rendered.')
    setError('')
    setSaving(false)
    onClipUpdatedRef.current?.(updatedClip)
  }

  const handleRerender = async () => {
    if (saving || deleting || !clip?.id || !projectId) return

    setSaving(true)
    setJob(null)
    setError('')
    setSuccess('')

    try {
      // Refresh project settings immediately before rerender so any settings
      // saved elsewhere in the project are picked up by this clip.
      let latestProjectConfig = projectRenderConfig

      try {
        const response = await getProjectGenerationSettings(projectId)
        const fetchedConfig = extractProjectRenderConfig(response)

        if (fetchedConfig) {
          latestProjectConfig = normalizeRenderConfig(fetchedConfig)
          setProjectRenderConfig(latestProjectConfig)
        }
      } catch {
        // Projects without a settings record use the last loaded fallback.
      }

      const baseRenderConfig = normalizeRenderConfig(
        latestProjectConfig || readRenderConfig(clip)
      )

      // The editor exposes only animation, enabled state and position.
      // All other caption appearance values come from the latest project.
      const updatedCaptionConfig = normalizeCaptionConfig({
        ...baseRenderConfig.captions,
        animation: captionConfig.animation,
        enabled: captionsEnabled,
        position: captionPosition,
      })

      const updatedRenderConfig = {
        ...baseRenderConfig,
        captions: updatedCaptionConfig,
      }

      const createdJob = await rerenderGeneratedClip(
        projectId,
        clip.id,
        {
          captions_enabled: captionsEnabled,
          caption_style: ACTIVE_CAPTION_STYLE,
          caption_position: captionPosition,
          layout_template: ACTIVE_LAYOUT,
          render_config: updatedRenderConfig,
        }
      )

      const status = String(createdJob?.status || '').toLowerCase()

      if (status === 'completed') {
        await finishAlreadyCompletedJob(createdJob)
        return
      }

      if (status === 'failed' || status === 'cancelled') {
        setJob(createdJob)
        setError(
          createdJob.error_message || 'Unable to re-render this clip.'
        )
        setSaving(false)
        return
      }

      setJob(createdJob)
    } catch (err) {
      setError(err.message || 'Unable to start clip re-render.')
      setSaving(false)
    }
  }

  const handleDeleteClip = async () => {
    if (!clip?.id || saving || deleting) return

    setDeleting(true)
    setError('')
    setSuccess('')

    try {
      if (videoRef.current) {
        videoRef.current.pause()
      }

      await deleteGeneratedClip(clip.id)

      const deletedClipId = clip.id
      setPlaying(false)
      setShowDeleteConfirmation(false)
      onClipDeletedRef.current?.(deletedClipId)
    } catch (err) {
      setError(
        err.message || 'Unable to delete this clip. Please try again.'
      )
      setDeleting(false)
    }
  }

  const videoUrl = clip?.id
    ? `${getGeneratedClipVideoUrl(clip.id)}?v=${videoVersion}`
    : ''

  const hasRealProgress =
    job?.progress !== undefined &&
    job?.progress !== null &&
    Number.isFinite(Number(job.progress))

  const progress = hasRealProgress
    ? Math.max(0, Math.min(100, Number(job.progress)))
    : 0

  const isProcessing = saving && isActiveJob(job?.status)

  if (!clip) {
    return (
      <div className="cpe-empty">
        <Video size={28} />
        <p>No clip selected.</p>
      </div>
    )
  }

  return (
    <>
      <div
        className="cpe-editor-modal-backdrop"
        onMouseDown={(event) => {
          if (
            event.target === event.currentTarget &&
            !deleting &&
            !showDeleteConfirmation
          ) {
            handleClose()
          }
        }}
      >
        <section
          className="cpe-editor-modal"
          role="dialog"
          aria-modal="true"
          aria-label={`Clip editor: ${clip.title || `Clip ${clipNumber || 1}`}`}
        >
          <div className="cpe-editor-modal-topbar">
            <div className="cpe-editor-modal-brand">
              <span className="cpe-editor-modal-icon">
                <Video size={17} />
              </span>
              <div>
                <span> DANICLIP STUDIO </span>
                <strong>Clip Editor</strong>
              </div>
            </div>

            <button
              type="button"
              className="cpe-editor-modal-close"
              onClick={handleClose}
              disabled={deleting}
              aria-label="Close clip editor"
              title="Close editor"
            >
              <X size={19} />
            </button>
          </div>

          <div className="cpe-editor-modal-scroll">
            <section className="cpe-editor">
              <div className="cpe-heading">
                <div>
                  <span className="cpe-eyebrow">CLIP WORKSPACE</span>
                  <h3>{clip.title || `Clip #${clipNumber || 1}`}</h3>
                  <p>
                    {Number(clip.duration || 0).toFixed(1)} seconds
                    {' ┬╖ '}
                    {clip.video_format || '9:16'}
                  </p>
                </div>
                <span className="cpe-clip-id">CLIP #{clipNumber || 1}</span>
              </div>

              <div className="cpe-player">
                <video
                  key={`${clip.id}-${videoVersion}`}
                  ref={videoRef}
                  src={videoUrl}
                  controls
                  playsInline
                  preload="metadata"
                  onPlay={() => setPlaying(true)}
                  onPause={() => setPlaying(false)}
                  onError={() => setError('Unable to load the clip video.')}
                />

                <div className="cpe-player-actions">
                  <button
                    type="button"
                    onClick={handlePlayPause}
                    title={playing ? 'Pause' : 'Play'}
                  >
                    {playing ? <Pause size={17} /> : <Play size={17} />}
                    {playing ? 'Pause' : 'Play'}
                  </button>

                  <button
                    type="button"
                    onClick={handleFullscreen}
                    title="Fullscreen"
                  >
                    <Maximize size={17} />
                    Fullscreen
                  </button>

                  <a
                    className="cpe-download-button"
                    href={videoUrl}
                    download={`DaniClip-${clipNumber || 1}.mp4`}
                    title="Download this clip"
                  >
                    <Download size={17} />
                    Download Clip
                  </a>
                </div>
              </div>

              <div className="cpe-settings">
                <div className="cpe-section-title">
                  <Captions size={19} />
                  <h4>Caption Settings</h4>
                </div>

                <label className="cpe-toggle">
                  <input
                    type="checkbox"
                    checked={captionsEnabled}
                    disabled={saving || deleting}
                    onChange={(event) =>
                      setCaptionsEnabled(event.target.checked)
                    }
                  />
                  <span>Enable DaniClip captions</span>
                </label>

                <div className="cpe-fields">
                  <label>
                    Caption Animation
                    <select
                      value={captionConfig.animation}
                      disabled={!captionsEnabled || saving || deleting}
                      onChange={(event) =>
                        updateCaptionConfig('animation', event.target.value)
                      }
                    >
                      {CAPTION_ANIMATIONS.map((animation) => (
                        <option
                          key={animation.value}
                          value={animation.value}
                        >
                          {animation.label}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Caption Position
                    <select
                      value={captionPosition}
                      disabled={!captionsEnabled || saving || deleting}
                      onChange={(event) => {
                        setCaptionPosition(event.target.value)
                        updateCaptionConfig('position', event.target.value)
                      }}
                    >
                      {CAPTION_POSITIONS.map((position) => (
                        <option key={position.value} value={position.value}>
                          {position.label}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <p className="cpe-animation-description">
                  {CAPTION_ANIMATIONS.find(
                    (item) => item.value === captionConfig.animation
                  )?.description}
                </p>

                {error && (
                  <div className="cpe-message cpe-error">
                    <AlertCircle size={17} />
                    {error}
                  </div>
                )}

                {success && (
                  <div className="cpe-message cpe-success">
                    <CheckCircle2 size={17} />
                    {success}
                  </div>
                )}

                {saving && (
                  <div className="cpe-progress">
                    <div
                      className="cpe-progress-ring"
                      style={{
                        background:
                          hasRealProgress && isProcessing
                            ? `conic-gradient(currentColor ${progress * 3.6}deg, #343044 0deg)`
                            : 'conic-gradient(currentColor 25%, #343044 0deg)',
                      }}
                    >
                      <span>
                        {hasRealProgress && isProcessing
                          ? `${progress}%`
                          : '...'}
                      </span>
                    </div>

                    <div>
                      <strong>
                        {!job
                          ? 'Starting re-render'
                          : job.status === 'queued' ||
                              job.status === 'pending'
                            ? 'Waiting in queue'
                            : 'Re-rendering clip'}
                      </strong>
                      <p>
                        {job?.status === 'processing'
                          ? 'Applying your clip settings...'
                          : 'Your clip will update automatically.'}
                      </p>
                    </div>
                  </div>
                )}

                <button
                  type="button"
                  className="cpe-save-button"
                  onClick={handleRerender}
                  disabled={saving || deleting}
                  aria-busy={saving}
                >
                  {saving ? (
                    <>
                      <RefreshCw size={18} className="cpe-spin" />
                      Re-rendering...
                    </>
                  ) : (
                    <>
                      <Save size={18} />
                      Save & Re-render This Clip
                    </>
                  )}
                </button>

                <div className="cpe-delete-section">
                  <button
                    type="button"
                    className="cpe-delete-button"
                    onClick={() => {
                      setError('')
                      setShowDeleteConfirmation(true)
                    }}
                    disabled={saving || deleting}
                  >
                    <Trash2 size={18} />
                    Delete This Clip
                  </button>
                </div>
              </div>
            </section>
          </div>
        </section>
      </div>

      {showDeleteConfirmation && (
        <div
          className="cpe-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !deleting) {
              setShowDeleteConfirmation(false)
            }
          }}
        >
          <div
            className="cpe-delete-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="cpe-delete-modal-title"
            aria-describedby="cpe-delete-modal-description"
          >
            <div className="cpe-modal-top">
              <div className="cpe-modal-icon">
                <Trash2 size={23} />
              </div>
              <button
                type="button"
                className="cpe-modal-close"
                aria-label="Close confirmation"
                onClick={() => setShowDeleteConfirmation(false)}
                disabled={deleting}
              >
                <X size={19} />
              </button>
            </div>

            <span className="cpe-modal-eyebrow">PERMANENT ACTION</span>
            <h3 id="cpe-delete-modal-title">Delete this clip?</h3>
            <p id="cpe-delete-modal-description">
              This will permanently delete{' '}
              <strong>{clip.title || `Clip #${clipNumber || 1}`}</strong> and
              its generated video file from your PC. Your original source
              video and all other clips will remain safe.
            </p>

            <div className="cpe-modal-warning">
              <AlertCircle size={17} />
              <span>This action cannot be undone.</span>
            </div>

            <div className="cpe-modal-actions">
              <button
                type="button"
                className="cpe-modal-cancel"
                onClick={() => setShowDeleteConfirmation(false)}
                disabled={deleting}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cpe-modal-confirm"
                onClick={handleDeleteClip}
                disabled={deleting}
              >
                {deleting ? (
                  <>
                    <RefreshCw size={16} className="cpe-spin" />
                    Deleting...
                  </>
                ) : (
                  <>
                    <Trash2 size={16} />
                    Delete Clip
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
