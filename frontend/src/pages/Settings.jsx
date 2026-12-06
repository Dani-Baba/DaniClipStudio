
import { useState } from 'react'
import {
  Settings2, Monitor, Cpu, Languages, Video, Captions,
  HardDrive, Info, RotateCcw, Sparkles, Check,
  Smartphone, Layers, Gamepad2, Maximize, Zap,
  Save, ShieldCheck
} from 'lucide-react'
import './Settings.css'

const defaultSettings = {
  theme: 'Dark',
  startupPage: 'Dashboard',
  processingMode: 'Offline',
  performance: 'Balanced',
  transcriptionLanguage: 'English',
  model: 'Parakeet TDT 0.6B v2 INT8',
  clipDuration: 'Auto',
  clipCount: 'Auto',
  aspectRatio: '9:16',
  defaultLayout: 'Auto Detect',
  hookEnabled: true,
  captionsEnabled: true,
  captionLanguage: 'English',
  captionFont: 'Arial',
  captionSize: 'Medium',
  captionPosition: 'Bottom Center',
  highlightColor: '#FFD54A',
  autoBackup: true,
}

const sections = [
  { id: 'general', label: 'General', icon: Settings2 },
  { id: 'appearance', label: 'Appearance', icon: Monitor },
  { id: 'processing', label: 'AI & Processing', icon: Cpu },
  { id: 'transcription', label: 'Transcription', icon: Languages },
  { id: 'generation', label: 'Clip Generation', icon: Video },
  { id: 'captions', label: 'Captions', icon: Captions },
  { id: 'storage', label: 'Storage & Backup', icon: HardDrive },
  { id: 'about', label: 'About', icon: Info },
]

const layouts = [
  {
    id: 'Auto Detect',
    name: 'AI Auto Detect',
    description: 'AI recommends the most suitable layout',
    icon: Sparkles,
    tag: 'Recommended',
  },
  {
    id: 'Blur Background',
    name: 'Blur Background',
    description: 'Blurred background with centered video',
    icon: Smartphone,
  },
  {
    id: 'Streamer + Gameplay',
    name: 'Streamer + Gameplay',
    description: 'Streamer on top, gameplay below',
    icon: Gamepad2,
  },
  {
    id: 'Split Screen',
    name: 'Split Screen',
    description: 'Two video sections in one frame',
    icon: Layers,
  },
  {
    id: 'Full Screen + Captions',
    name: 'Full Screen',
    description: 'Full video with animated captions',
    icon: Maximize,
  },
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

function SelectControl({ value, onChange, options }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map((option) => (
        <option key={option} value={option}>{option}</option>
      ))}
    </select>
  )
}

function Toggle({ checked, onChange }) {
  return (
    <button
      type="button"
      className={`settings-toggle ${checked ? 'active' : ''}`}
      onClick={() => onChange(!checked)}
      aria-pressed={checked}
    >
      <span />
    </button>
  )
}

function Settings() {
  const [activeSection, setActiveSection] = useState('general')
  const [settings, setSettings] = useState(defaultSettings)

  function updateSetting(key, value) {
    setSettings((previous) => ({ ...previous, [key]: value }))
  }

  function resetSettings() {
    setSettings({ ...defaultSettings })
  }

  const activeLabel = sections.find((item) => item.id === activeSection)?.label

  return (
    <div className="settings-page">
      <div className="settings-heading">
        <div>
          <div className="settings-eyebrow">
            <Settings2 size={15} /> WORKSPACE PREFERENCES
          </div>
          <h1>Settings</h1>
          <p>Customize your DaniClip Studio experience.</p>
        </div>

        <button className="settings-reset-btn" onClick={resetSettings}>
          <RotateCcw size={16} />
          Reset defaults
        </button>
      </div>

      <div className="settings-layout">
        <aside className="settings-sidebar">
          <div className="settings-sidebar-title">PREFERENCES</div>

          {sections.map((section) => {
            const Icon = section.icon

            return (
              <button
                key={section.id}
                className={`settings-nav-item ${activeSection === section.id ? 'selected' : ''}`}
                onClick={() => setActiveSection(section.id)}
              >
                <Icon size={18} />
                <span>{section.label}</span>
                {activeSection === section.id && <span className="settings-nav-indicator" />}
              </button>
            )
          })}
        </aside>

        <main className="settings-content">
          <div className="settings-section-heading">
            <div>
              <span className="settings-section-kicker">CONFIGURATION</span>
              <h2>{activeLabel}</h2>
            </div>
            <span className="settings-local-label">
              <ShieldCheck size={14} /> Local preferences
            </span>
          </div>

          {activeSection === 'general' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Settings2 size={19} />
                <div>
                  <h3>General Preferences</h3>
                  <p>Configure your basic application experience.</p>
                </div>
              </div>

              <SettingRow title="Application name" description="Your video editing workspace">
                <div className="settings-static-value">DaniClip Studio</div>
              </SettingRow>

              <SettingRow title="Startup page" description="Choose the page shown when the app opens">
                <SelectControl value={settings.startupPage} onChange={(v) => updateSetting('startupPage', v)} options={['Dashboard', 'New Project', 'AI Viral Clips', 'My Projects']} />
              </SettingRow>

              <SettingRow title="Default theme" description="Choose your preferred interface appearance">
                <SelectControl value={settings.theme} onChange={(v) => updateSetting('theme', v)} options={['Dark', 'Light', 'System']} />
              </SettingRow>
            </div>
          )}

          {activeSection === 'appearance' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Monitor size={19} />
                <div>
                  <h3>Appearance</h3>
                  <p>Choose how your workspace should look.</p>
                </div>
              </div>

              <div className="settings-theme-options">
                {['Dark', 'Light', 'System'].map((theme) => (
                  <button
                    key={theme}
                    className={`settings-theme-option ${settings.theme === theme ? 'selected' : ''}`}
                    onClick={() => updateSetting('theme', theme)}
                  >
                    <div className={`settings-theme-preview ${theme.toLowerCase()}`}>
                      <span />
                      <span />
                      <span />
                    </div>
                    <div className="settings-theme-label">
                      {theme}
                      {settings.theme === theme && <Check size={15} />}
                    </div>
                  </button>
                ))}
              </div>

              <div className="settings-info-note">
                Theme selection is currently a preference preview. Global theme switching will be connected later.
              </div>
            </div>
          )}

          {activeSection === 'processing' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Cpu size={19} />
                <div>
                  <h3>AI & Processing</h3>
                  <p>Control how DaniClip Studio processes your videos.</p>
                </div>
              </div>

              <SettingRow title="Processing mode" description="Choose local or cloud-based AI processing">
                <SelectControl value={settings.processingMode} onChange={(v) => updateSetting('processingMode', v)} options={['Offline', 'Online']} />
              </SettingRow>

              <SettingRow title="Performance profile" description="Balance processing speed and system resources">
                <SelectControl value={settings.performance} onChange={(v) => updateSetting('performance', v)} options={['Balanced', 'Performance', 'Low Resource']} />
              </SettingRow>

              <div className="settings-info-note">
                <Zap size={16} />
                Your PC has limited system resources. Balanced processing is a sensible starting preference.
              </div>
            </div>
          )}

          {activeSection === 'transcription' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Languages size={19} />
                <div>
                  <h3>Transcription Settings</h3>
                  <p>Configure speech recognition preferences.</p>
                </div>
              </div>

              <SettingRow title="Transcription language" description="Language used for speech recognition">
                <SelectControl value={settings.transcriptionLanguage} onChange={(v) => updateSetting('transcriptionLanguage', v)} options={['English']} />
              </SettingRow>

              <SettingRow title="Recognition model" description="Current planned offline transcription model">
                <div className="settings-static-value">Parakeet TDT 0.6B v2 INT8</div>
              </SettingRow>

              <div className="settings-info-note">
                <Info size={16} />
                English is supported for the initial release. Additional language packs are planned for the future.
              </div>
            </div>
          )}

          {activeSection === 'generation' && (
            <>
              <div className="settings-card">
                <div className="settings-card-heading">
                  <Video size={19} />
                  <div>
                    <h3>Default Clip Settings</h3>
                    <p>Set your preferred output format and clip settings.</p>
                  </div>
                </div>

                <SettingRow title="Default clip duration" description="Preferred length of generated clips">
                  <SelectControl value={settings.clipDuration} onChange={(v) => updateSetting('clipDuration', v)} options={['Auto', '15–30 seconds', '30–60 seconds', '60–90 seconds']} />
                </SettingRow>

                <SettingRow title="Number of clips" description="How many clips should be generated">
                  <SelectControl value={settings.clipCount} onChange={(v) => updateSetting('clipCount', v)} options={['Auto', '3 clips', '5 clips', '10 clips']} />
                </SettingRow>

                <SettingRow title="Aspect ratio" description="Default video dimensions">
                  <SelectControl value={settings.aspectRatio} onChange={(v) => updateSetting('aspectRatio', v)} options={['9:16', '16:9', '1:1']} />
                </SettingRow>
              </div>

              <div className="settings-card">
                <div className="settings-card-heading">
                  <Sparkles size={19} />
                  <div>
                    <h3>Default Clip Layout</h3>
                    <p>Choose the visual arrangement used as your default.</p>
                  </div>
                </div>

                <div className="settings-layout-grid">
                  {layouts.map((layout) => {
                    const Icon = layout.icon
                    const selected = settings.defaultLayout === layout.id

                    return (
                      <button
                        key={layout.id}
                        className={`settings-layout-option ${selected ? 'selected' : ''}`}
                        onClick={() => updateSetting('defaultLayout', layout.id)}
                      >
                        <div className="settings-layout-visual">
                          <Icon size={27} />
                          {selected && <span className="settings-layout-check"><Check size={13} /></span>}
                        </div>
                        <div className="settings-layout-copy">
                          <div className="settings-layout-name">
                            {layout.name}
                            {layout.tag && <span>{layout.tag}</span>}
                          </div>
                          <p>{layout.description}</p>
                        </div>
                      </button>
                    )
                  })}
                </div>

                <div className="settings-info-note">
                  AI layout detection and live preview will be connected to the clip generation workflow later.
                </div>
              </div>

              <div className="settings-card">
                <div className="settings-card-heading">
                  <Sparkles size={19} />
                  <div>
                    <h3>Hook Preferences</h3>
                    <p>Choose whether clips should include an opening hook.</p>
                  </div>
                </div>
                <SettingRow title="Enable opening hook" description="Show a short attention-grabbing text hook">
                  <Toggle checked={settings.hookEnabled} onChange={(v) => updateSetting('hookEnabled', v)} />
                </SettingRow>
              </div>
            </>
          )}

          {activeSection === 'captions' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <Captions size={19} />
                <div>
                  <h3>Caption Preferences</h3>
                  <p>Customize the default subtitle appearance.</p>
                </div>
              </div>

              <SettingRow title="Enable captions" description="Include captions in generated clips">
                <Toggle checked={settings.captionsEnabled} onChange={(v) => updateSetting('captionsEnabled', v)} />
              </SettingRow>

              <SettingRow title="Caption language" description="Language for displayed captions">
                <SelectControl value={settings.captionLanguage} onChange={(v) => updateSetting('captionLanguage', v)} options={['English']} />
              </SettingRow>

              <SettingRow title="Caption font" description="Default subtitle font">
                <SelectControl value={settings.captionFont} onChange={(v) => updateSetting('captionFont', v)} options={['Arial', 'Inter', 'Roboto', 'Montserrat']} />
              </SettingRow>

              <SettingRow title="Caption size" description="Default subtitle text size">
                <SelectControl value={settings.captionSize} onChange={(v) => updateSetting('captionSize', v)} options={['Small', 'Medium', 'Large', 'Extra Large']} />
              </SettingRow>

              <SettingRow title="Caption position" description="Where captions appear in the video">
                <SelectControl value={settings.captionPosition} onChange={(v) => updateSetting('captionPosition', v)} options={['Bottom Center', 'Center', 'Top Center']} />
              </SettingRow>

              <SettingRow title="Highlight color" description="Color used for highlighted caption words">
                <div className="settings-color-control">
                  <input type="color" value={settings.highlightColor} onChange={(e) => updateSetting('highlightColor', e.target.value)} />
                  <span>{settings.highlightColor.toUpperCase()}</span>
                </div>
              </SettingRow>

              <div className="settings-caption-preview">
                <span>CAPTION PREVIEW</span>
                <div style={{ fontFamily: settings.captionFont, fontSize: settings.captionSize === 'Small' ? 14 : settings.captionSize === 'Large' ? 23 : settings.captionSize === 'Extra Large' ? 28 : 18 }}>
                  This is your <strong style={{ color: settings.highlightColor }}>caption</strong> style
                </div>
                <small>{settings.captionPosition}</small>
              </div>
            </div>
          )}

          {activeSection === 'storage' && (
            <div className="settings-card">
              <div className="settings-card-heading">
                <HardDrive size={19} />
                <div>
                  <h3>Storage & Backup</h3>
                  <p>Manage local data and backup preferences.</p>
                </div>
              </div>

              <SettingRow title="Data directory" description="Location of your local DaniClip Studio data">
                <div className="settings-static-value settings-path">D:\DaniClipStudio\DaniClip-Data</div>
              </SettingRow>

              <SettingRow title="Automatic backups" description="Preference for scheduled local backups">
                <Toggle checked={settings.autoBackup} onChange={(v) => updateSetting('autoBackup', v)} />
              </SettingRow>

              <div className="settings-info-note">
                Your project data is designed to remain on your local computer. Backup controls will be connected to the backend later.
              </div>
            </div>
          )}

          {activeSection === 'about' && (
            <div className="settings-card settings-about-card">
              <div className="settings-about-logo">
                <Sparkles size={34} />
              </div>
              <h2>DaniClip Studio</h2>
              <p className="settings-about-subtitle">AI-powered video clipping workspace</p>

              <div className="settings-about-details">
                <div><span>Version</span><strong>Development Build</strong></div>
                <div><span>Application</span><strong>DaniClip Studio</strong></div>
                <div><span>Processing</span><strong>Offline-first</strong></div>
                <div><span>Creator</span><strong>Danish AI Automation & Software Engineer</strong></div>
              </div>
            </div>
          )}

          <div className="settings-footer-note">
            <Info size={15} />
            Preferences currently apply within this page session only. Persistent saving will be implemented later.
          </div>
        </main>
      </div>
    </div>
  )
}

export default Settings
