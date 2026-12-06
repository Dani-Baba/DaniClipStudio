
import { useState } from 'react'
import {
  ArrowLeft, Scissors, MousePointer2, Hand, Type,
  Volume2, ZoomIn, ZoomOut, Play, Pause, SkipBack,
  SkipForward, Maximize2, Plus, Minus, Trash2,
  Film, Captions, Image, Music2, Settings2,
  Download, Undo2, Redo2, MoreHorizontal,
  Layers3, Sparkles, Clock3, ChevronDown
} from 'lucide-react'
import { Link } from 'react-router'
import './ManualVideoEditor.css'

const initialTracks = [
  {
    id: 1,
    name: 'Video Track 1',
    type: 'video',
    icon: Film,
    clips: [{ name: 'Main Video.mp4', start: 0, width: 66, color: 'purple' }],
  },
  {
    id: 2,
    name: 'Captions',
    type: 'captions',
    icon: Captions,
    clips: [{ name: 'Subtitle Track', start: 0, width: 48, color: 'blue' }],
  },
  {
    id: 3,
    name: 'Audio Track',
    type: 'audio',
    icon: Music2,
    clips: [{ name: 'Original Audio', start: 0, width: 66, color: 'green' }],
  },
]

function ManualVideoEditor() {
  const [activeTool, setActiveTool] = useState('select')
  const [isPlaying, setIsPlaying] = useState(false)
  const [activeTab, setActiveTab] = useState('video')
  const [tracks] = useState(initialTracks)
  const [zoom, setZoom] = useState(100)
  const [selectedClip, setSelectedClip] = useState('Main Video.mp4')
  const [aspectRatio, setAspectRatio] = useState('9:16')
  const [volume, setVolume] = useState(80)

  const tools = [
    { id: 'select', label: 'Select', icon: MousePointer2 },
    { id: 'hand', label: 'Move', icon: Hand },
    { id: 'split', label: 'Split', icon: Scissors },
    { id: 'text', label: 'Text', icon: Type },
  ]

  const timelineMarks = ['00:00', '00:05', '00:10', '00:15', '00:20', '00:25']

  return (
    <main className="editor-page">
      <header className="editor-topbar">
        <div className="editor-project-info">
          <Link to="/projects" className="editor-back">
            <ArrowLeft size={18} />
          </Link>
          <div>
            <span className="editor-eyebrow">EDITING WORKSPACE</span>
            <h1>Manual Video Editor</h1>
          </div>
          <span className="editor-save-status">
            <span /> Local workspace
          </span>
        </div>

        <div className="editor-top-actions">
          <button className="editor-icon-button" title="Undo">
            <Undo2 size={17} />
          </button>
          <button className="editor-icon-button" title="Redo">
            <Redo2 size={17} />
          </button>
          <button className="editor-settings-button">
            <Settings2 size={16} /> Settings
          </button>
          <button className="editor-export-button">
            <Download size={16} /> Export
          </button>
        </div>
      </header>

      <section className="editor-workspace">
        <aside className="editor-tool-rail">
          <div className="editor-rail-label">TOOLS</div>
          {tools.map((tool) => {
            const Icon = tool.icon
            return (
              <button
                key={tool.id}
                className={`editor-tool-button ${activeTool === tool.id ? 'active' : ''}`}
                onClick={() => setActiveTool(tool.id)}
                title={tool.label}
              >
                <Icon size={19} />
                <span>{tool.label}</span>
              </button>
            )
          })}
          <div className="editor-rail-divider" />
          <button
            className="editor-tool-button"
            title="Add media"
            onClick={() => setActiveTab('media')}
          >
            <Image size={19} />
            <span>Media</span>
          </button>
          <button
            className="editor-tool-button"
            title="Add captions"
            onClick={() => setActiveTab('captions')}
          >
            <Captions size={19} />
            <span>Captions</span>
          </button>
          <button
            className="editor-tool-button"
            title="Audio"
            onClick={() => setActiveTab('audio')}
          >
            <Music2 size={19} />
            <span>Audio</span>
          </button>
        </aside>

        <section className="editor-preview-column">
          <div className="editor-panel-heading">
            <div>
              <span className="editor-section-kicker">CANVAS</span>
              <h2>Preview</h2>
            </div>
            <div className="editor-preview-options">
              <button className="editor-small-select">
                <span>{aspectRatio}</span>
                <ChevronDown size={14} />
              </button>
              <button className="editor-icon-button" title="Fullscreen">
                <Maximize2 size={16} />
              </button>
            </div>
          </div>

          <div className="editor-preview-stage">
            <div className={`editor-video-frame ratio-${aspectRatio.replace(':', '-')}`}>
              <div className="editor-video-glow" />
              <div className="editor-preview-placeholder">
                <div className="editor-film-icon">
                  <Film size={35} />
                </div>
                <span className="editor-preview-title">VIDEO PREVIEW</span>
                <p>Your video preview will appear here</p>
                <span className="editor-preview-subtitle">
                  Import a video to start editing
                </span>
              </div>
              <div className="editor-frame-watermark">DANICLIP STUDIO</div>
            </div>
          </div>

          <div className="editor-player-controls">
            <div className="editor-player-left">
              <button className="editor-player-button" title="Previous">
                <SkipBack size={17} />
              </button>
              <button
                className="editor-play-button"
                onClick={() => setIsPlaying(!isPlaying)}
                title={isPlaying ? 'Pause' : 'Play'}
              >
                {isPlaying ? <Pause size={19} /> : <Play size={19} fill="currentColor" />}
              </button>
              <button className="editor-player-button" title="Next">
                <SkipForward size={17} />
              </button>
              <span className="editor-timecode">00:00:00 <i>/</i> 00:00:00</span>
            </div>
            <div className="editor-player-right">
              <Volume2 size={16} />
              <input
                type="range"
                min="0"
                max="100"
                value={volume}
                onChange={(event) => setVolume(Number(event.target.value))}
                aria-label="Preview volume"
              />
            </div>
          </div>

          <section className="editor-timeline-panel">
            <div className="editor-timeline-header">
              <div>
                <span className="editor-section-kicker">SEQUENCE</span>
                <h2>Timeline</h2>
              </div>
              <div className="editor-timeline-actions">
                <button className="editor-icon-button" title="Add track">
                  <Plus size={17} />
                </button>
                <button className="editor-icon-button" title="More options">
                  <MoreHorizontal size={18} />
                </button>
              </div>
            </div>

            <div className="editor-timeline-toolbar">
              <div className="editor-timeline-time">00:00:00</div>
              <div className="editor-zoom-controls">
                <button onClick={() => setZoom(Math.max(50, zoom - 10))}>
                  <ZoomOut size={15} />
                </button>
                <span>{zoom}%</span>
                <button onClick={() => setZoom(Math.min(150, zoom + 10))}>
                  <ZoomIn size={15} />
                </button>
              </div>
            </div>

            <div className="editor-timeline-scroll">
              <div className="editor-timeline-ruler">
                <div className="editor-track-name-spacer" />
                <div className="editor-ruler-marks">
                  {timelineMarks.map((mark) => (
                    <span key={mark}>{mark}</span>
                  ))}
                </div>
              </div>

              {tracks.map((track) => {
                const Icon = track.icon
                return (
                  <div className="editor-track-row" key={track.id}>
                    <div className="editor-track-label">
                      <Icon size={15} />
                      <span>{track.name}</span>
                      <button title="Track options">
                        <MoreHorizontal size={15} />
                      </button>
                    </div>
                    <div className="editor-track-content">
                      {track.clips.map((clip) => (
                        <button
                          key={clip.name}
                          className={`editor-clip-block ${clip.color} ${selectedClip === clip.name ? 'selected' : ''}`}
                          style={{ left: `${clip.start}%`, width: `${clip.width}%` }}
                          onClick={() => setSelectedClip(clip.name)}
                        >
                          <span>{clip.name}</span>
                          {track.type === 'audio' && <div className="editor-waveform" />}
                        </button>
                      ))}
                    </div>
                  </div>
                )
              })}
              <div className="editor-playhead" />
            </div>
            <div className="editor-timeline-empty-note">
              <InfoIcon /> Demo timeline — real editing controls will be connected later.
            </div>
          </section>
        </section>

        <aside className="editor-inspector">
          <div className="editor-inspector-tabs">
            <button
              className={activeTab === 'video' ? 'active' : ''}
              onClick={() => setActiveTab('video')}
            >
              Properties
            </button>
            <button
              className={activeTab !== 'video' ? 'active' : ''}
              onClick={() => setActiveTab('media')}
            >
              Media
            </button>
          </div>

          {activeTab === 'video' ? (
            <div className="editor-inspector-content">
              <div className="editor-inspector-title">
                <div>
                  <span className="editor-section-kicker">INSPECTOR</span>
                  <h2>Clip Properties</h2>
                </div>
                <Layers3 size={19} />
              </div>

              <div className="editor-selected-card">
                <div className="editor-selected-icon"><Film size={20} /></div>
                <div>
                  <strong>{selectedClip}</strong>
                  <span>Selected timeline item</span>
                </div>
              </div>

              <div className="editor-property-group">
                <label>Canvas ratio</label>
                <div className="editor-ratio-options">
                  {['9:16', '16:9', '1:1'].map((ratio) => (
                    <button
                      key={ratio}
                      className={aspectRatio === ratio ? 'active' : ''}
                      onClick={() => setAspectRatio(ratio)}
                    >
                      {ratio}
                    </button>
                  ))}
                </div>
              </div>

              <div className="editor-property-group">
                <label>Transform</label>
                <div className="editor-property-row">
                  <span>Position X</span>
                  <input value="0" readOnly />
                </div>
                <div className="editor-property-row">
                  <span>Position Y</span>
                  <input value="0" readOnly />
                </div>
                <div className="editor-property-row">
                  <span>Scale</span>
                  <input value="100%" readOnly />
                </div>
                <div className="editor-property-row">
                  <span>Rotation</span>
                  <input value="0°" readOnly />
                </div>
              </div>

              <div className="editor-property-group">
                <label>Clip actions</label>
                <button className="editor-action-row" onClick={() => setActiveTool('split')}>
                  <Scissors size={16} /> Split selected clip
                </button>
                <button className="editor-action-row danger">
                  <Trash2 size={16} /> Remove selected clip
                </button>
              </div>

              <div className="editor-inspector-tip">
                <Sparkles size={17} />
                <p>Select a timeline item to inspect its editing properties.</p>
              </div>
            </div>
          ) : (
            <div className="editor-inspector-content">
              <div className="editor-inspector-title">
                <div>
                  <span className="editor-section-kicker">ASSETS</span>
                  <h2>Project Media</h2>
                </div>
                <Image size={19} />
              </div>
              <div className="editor-media-empty">
                <div><Image size={27} /></div>
                <strong>No media imported</strong>
                <p>Your project videos, images and audio will appear here.</p>
                <Link to="/new-project">Open New Project</Link>
              </div>
            </div>
          )}
        </aside>
      </section>
    </main>
  )
}

function InfoIcon() {
  return <Clock3 size={14} />
}

export default ManualVideoEditor
