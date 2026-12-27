
import { useEffect, useState } from 'react'
import {
  Settings2,
  AppWindow,
  Cpu,
  Languages,
  HardDrive,
  Info,
  RefreshCw,
  ShieldCheck,
  Database,
  Folder,
  Clock3,
  Archive,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
} from 'lucide-react'
import { getBackendStatus } from '../services/api'
import './Settings.css'

const sections = [
  { id: 'application', label: 'Application', icon: AppWindow },
  { id: 'processing', label: 'Processing', icon: Cpu },
  { id: 'transcription', label: 'Transcription', icon: Languages },
  { id: 'storage', label: 'Storage & Backup', icon: HardDrive },
  { id: 'about', label: 'About', icon: Info },
]

function SettingRow({ title, description, children }) {
  return (
    <div className="setting-row">
      <div className="setting-row-info">
        <h4>{title}</h4>
        <p>{description}</p>
      </div>
      <div className="setting-row-control">{children}</div>
    </div>
  )
}

function InfoValue({ children, className = '' }) {
  return (
    <div className={`settings-static-value ${className}`}>
      {children}
    </div>
  )
}

function Settings() {
  const [activeSection, setActiveSection] = useState('application')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [backendMessage, setBackendMessage] = useState('')
  const [checking, setChecking] = useState(false)

  async function checkBackend() {
    setChecking(true)
    setBackendStatus('checking')
    setBackendMessage('Checking local backend connection...')

    try {
      const response = await getBackendStatus()

      if (
        response?.application === 'DaniClip Studio' &&
        response?.status === 'running'
      ) {
        setBackendStatus('connected')
        setBackendMessage('DaniClip Studio backend is responding.')
      } else {
        setBackendStatus('disconnected')
        setBackendMessage('Backend returned an unexpected response.')
      }
    } catch {
      setBackendStatus('disconnected')
      setBackendMessage('Unable to connect to the local backend.')
    } finally {
      setChecking(false)
    }
  }

  useEffect(() => {
    let mounted = true

    async function loadStatus() {
      try {
        const response = await getBackendStatus()

        if (!mounted) return

        if (
          response?.application === 'DaniClip Studio' &&
          response?.status === 'running'
        ) {
          setBackendStatus('connected')
          setBackendMessage('DaniClip Studio backend is responding.')
        } else {
          setBackendStatus('disconnected')
          setBackendMessage('Backend returned an unexpected response.')
        }
      } catch {
        if (!mounted) return

        setBackendStatus('disconnected')
        setBackendMessage('Unable to connect to the local backend.')
      }
    }

    loadStatus()

    return () => {
      mounted = false
    }
  }, [])

  const activeLabel = sections.find(
    (item) => item.id === activeSection
  )?.label

  return (
    <div className="settings-page">
      <div className="settings-heading">
        <div>
          <div className="settings-eyebrow">
            <Settings2 size={15} />
            WORKSPACE INFORMATION
          </div>
          <h1>Settings</h1>
          <p>Application configuration and system information.</p>
        </div>
      </div>

      <div className="settings-layout">
        <aside className="settings-sidebar">
          <div className="settings-sidebar-title">
            APPLICATION
          </div>

          {sections.map((section) => {
            const Icon = section.icon

            return (
              <button
                key={section.id}
                type="button"
                className={`settings-nav-item ${
                  activeSection === section.id ? 'selected' : ''
                }`}
                onClick={() => setActiveSection(section.id)}
              >
                <Icon size={18} />
                <span>{section.label}</span>

                {activeSection === section.id && (
                  <span className="settings-nav-indicator" />
                )}
              </button>
            )
          })}
        </aside>

        <main className="settings-content">
          <div className="settings-section-heading">
            <div>
              <span className="settings-section-kicker">
                SYSTEM INFORMATION
              </span>
              <h2>{activeLabel}</h2>
            </div>

            <span className="settings-local-label">
              <ShieldCheck size={14} />
              Local-first
            </span>
          </div>

          {activeSection === 'application' && (
            <>
              <div className="settings-card">
                <div className="settings-card-heading">
                  <AppWindow size={19} />
                  <div>
                    <h3>Application Overview</h3>
                    <p>
                      Basic information about your DaniClip Studio
                      workspace.
                    </p>
                  </div>
                </div>

                <SettingRow
                  title="Application name"
                  description="Current application"
                >
                  <InfoValue>DaniClip Studio</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Application architecture"
                  description="Where application processing takes place"
                >
                  <InfoValue>Local-first</InfoValue>
                </SettingRow>

                <SettingRow
                  title="User account"
                  description="Local single-user workspace"
                >
                  <InfoValue>No account required</InfoValue>
                </SettingRow>
              </div>

              <div className="settings-card">
                <div className="settings-card-heading">
                  <ShieldCheck size={19} />
                  <div>
                    <h3>Backend Connection</h3>
                    <p>
                      Live connection check with the local DaniClip
                      Studio backend.
                    </p>
                  </div>
                </div>

                <div className="settings-status-row">
                  <div className="settings-status-indicator">
                    {backendStatus === 'connected' && (
                      <CheckCircle2 size={21} />
                    )}

                    {backendStatus === 'disconnected' && (
                      <AlertCircle size={21} />
                    )}

                    {backendStatus === 'checking' && (
                      <LoaderCircle
                        size={21}
                        className="settings-spinner"
                      />
                    )}
                  </div>

                  <div className="settings-status-copy">
                    <strong>
                      {backendStatus === 'connected' && 'Backend Connected'}
                      {backendStatus === 'disconnected' && 'Backend Disconnected'}
                      {backendStatus === 'checking' && 'Checking Connection'}
                    </strong>
                    <span>{backendMessage}</span>
                  </div>

                  <button
                    type="button"
                    className="settings-refresh-btn"
                    onClick={checkBackend}
                    disabled={checking}
                    aria-label="Refresh backend connection"
                  >
                    <RefreshCw
                      size={15}
                      className={checking ? 'settings-spinner' : ''}
                    />
                    Refresh
                  </button>
                </div>
              </div>
            </>
          )}

          {activeSection === 'processing' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Cpu size={19} />
                <div>
                  <h3>Processing Architecture</h3>
                  <p>
                    Information about the current processing setup.
                  </p>
                </div>
              </div>

              <SettingRow
                title="Processing approach"
                description="Application processing architecture"
              >
                <InfoValue>Local processing</InfoValue>
              </SettingRow>

              <SettingRow
                title="AI execution"
                description="Configured local speech recognition"
              >
                <InfoValue>On-device</InfoValue>
              </SettingRow>

              <SettingRow
                title="Cloud AI"
                description="Cloud-based AI processing is not enabled"
              >
                <InfoValue>Not enabled</InfoValue>
              </SettingRow>
            </div>
          )}

          {activeSection === 'transcription' && (
            <>
              <div className="settings-card">
                <div className="settings-card-heading">
                  <Languages size={19} />
                  <div>
                    <h3>Speech Recognition</h3>
                    <p>
                      Current configured offline transcription engine.
                    </p>
                  </div>
                </div>

                <SettingRow
                  title="Recognition engine"
                  description="Speech recognition runtime"
                >
                  <InfoValue>sherpa-onnx</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Model"
                  description="Configured speech recognition model"
                >
                  <InfoValue className="settings-long-value">
                    Parakeet TDT 0.6B v2 INT8
                  </InfoValue>
                </SettingRow>

                <SettingRow
                  title="Language"
                  description="Configured transcription language"
                >
                  <InfoValue>English (en)</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Sample rate"
                  description="Audio input sample rate"
                >
                  <InfoValue>16,000 Hz</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Processing threads"
                  description="Configured model execution threads"
                >
                  <InfoValue>2</InfoValue>
                </SettingRow>
              </div>

              <div className="settings-info-note">
                <Info size={16} />
                These values describe the current configured defaults.
                They are informational and cannot be changed from this
                page.
              </div>
            </>
          )}

          {activeSection === 'storage' && (
            <>
              <div className="settings-card">
                <div className="settings-card-heading">
                  <Database size={19} />
                  <div>
                    <h3>Local Data Storage</h3>
                    <p>
                      Application data and database locations.
                    </p>
                  </div>
                </div>

                <SettingRow
                  title="Data directory"
                  description="Main application data folder"
                >
                  <InfoValue className="settings-path">
                    DaniClip-Data\
                  </InfoValue>
                </SettingRow>

                <SettingRow
                  title="Database"
                  description="Local SQLite database file"
                >
                  <InfoValue className="settings-path">
                    DaniClip-Data\daniclip.db
                  </InfoValue>
                </SettingRow>

                <SettingRow
                  title="Model storage"
                  description="Location for local AI model files"
                >
                  <InfoValue className="settings-path">
                    DaniClip-Data\models\
                  </InfoValue>
                </SettingRow>
              </div>

              <div className="settings-card">
                <div className="settings-card-heading">
                  <Archive size={19} />
                  <div>
                    <h3>Automatic Database Backup</h3>
                    <p>
                      Current automatic backup policy.
                    </p>
                  </div>
                </div>

                <SettingRow
                  title="Automatic backup"
                  description="Managed automatically by the backend"
                >
                  <InfoValue>Enabled</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Backup interval"
                  description="Scheduled backup interval"
                >
                  <InfoValue>
                    <Clock3 size={13} />
                    Every 24 hours
                  </InfoValue>
                </SettingRow>

                <SettingRow
                  title="Backup retention"
                  description="Maximum automatic backups retained"
                >
                  <InfoValue>7 backups</InfoValue>
                </SettingRow>

                <SettingRow
                  title="Backup directory"
                  description="Automatic SQLite backup location"
                >
                  <InfoValue className="settings-path">
                    DaniClip-Data\backups\automatic\
                  </InfoValue>
                </SettingRow>
              </div>

              <div className="settings-info-note">
                <Folder size={16} />
                Backup creation and retention are managed automatically.
                Manual backup and restore controls are not currently
                available in the application.
              </div>
            </>
          )}

          {activeSection === 'about' && (
            <div className="settings-card settings-about-card">
              <img
                className="settings-about-logo"
                src="/daniclip-icon.png"
                alt="DaniClip Studio logo"
              />

              <h2>DaniClip Studio</h2>

              <p className="settings-about-subtitle">
                Local-first video clipping workspace
              </p>

              <div className="settings-about-purpose">
                <h3>About the Software</h3>
                <p>
                  DaniClip Studio is a local-first video clipping
                  application designed to transform long-form videos
                  into engaging short-form clips using AI-assisted
                  transcription, clip generation, captions and video
                  editing tools.
                </p>
              </div>

              <div className="settings-about-developer">
                <span>DEVELOPED BY</span>
                <h3>Muhammad Danish</h3>
                <p>AI Automation &amp; Software Engineer</p>
              </div>

              <div className="settings-about-details">
                <div>
                  <span>Application</span>
                  <strong>DaniClip Studio</strong>
                </div>

                <div>
                  <span>Architecture</span>
                  <strong>Local-first</strong>
                </div>

                <div>
                  <span>Transcription</span>
                  <strong>Parakeet TDT 0.6B INT8</strong>
                </div>

                <div>
                  <span>Data storage</span>
                  <strong>Local SQLite</strong>
                </div>
              </div>
            </div>
          )}

          <div className="settings-footer-note">
            <Info size={15} />
            This page displays verified application information.
            Project-specific generation settings are managed separately
            within each project.
          </div>
        </main>
      </div>
    </div>
  )
}

export default Settings
