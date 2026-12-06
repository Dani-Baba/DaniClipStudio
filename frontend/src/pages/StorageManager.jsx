
import { useState } from 'react'
import {
  HardDrive,
  FolderOpen,
  Video,
  FileVideo,
  Image,
  Music2,
  Trash2,
  ShieldCheck,
  RefreshCw,
  ChevronRight,
  Database,
  Archive,
  Sparkles,
  AlertTriangle,
  Folder,
  Clock3,
} from 'lucide-react'
import './StorageManager.css'

function StorageManager() {
  const [activeFilter, setActiveFilter] = useState('All Files')

  const storageCategories = [
    {
      name: 'Projects',
      description: 'Project files and workspace data',
      size: '0 GB',
      percentage: 0,
      icon: FolderOpen,
      color: 'purple',
    },
    {
      name: 'Generated Clips',
      description: 'Your exported and generated clips',
      size: '0 GB',
      percentage: 0,
      icon: Video,
      color: 'blue',
    },
    {
      name: 'Original Videos',
      description: 'Imported source video files',
      size: '0 GB',
      percentage: 0,
      icon: FileVideo,
      color: 'pink',
    },
    {
      name: 'Other Files',
      description: 'Thumbnails, audio and supporting files',
      size: '0 GB',
      percentage: 0,
      icon: Archive,
      color: 'orange',
    },
  ]

  const filters = [
    'All Files',
    'Videos',
    'Projects',
    'Other',
  ]

  const fileCategories = [
    {
      name: 'Video Files',
      description: 'Imported videos and generated clips',
      icon: FileVideo,
      type: 'Videos',
    },
    {
      name: 'Project Data',
      description: 'Project settings and workspace information',
      icon: Folder,
      type: 'Projects',
    },
    {
      name: 'Thumbnails',
      description: 'Preview images and visual assets',
      icon: Image,
      type: 'Other',
    },
    {
      name: 'Audio Files',
      description: 'Extracted and supporting audio',
      icon: Music2,
      type: 'Other',
    },
  ]

  const visibleCategories = fileCategories.filter(
    (item) =>
      activeFilter === 'All Files' ||
      item.type === activeFilter
  )

  return (
    <main className="storage-page">
      <section className="storage-hero">
        <div className="storage-hero-content">
          <div className="storage-eyebrow">
            <span />
            LOCAL STORAGE CONTROL
          </div>

          <h1>Storage Manager</h1>

          <p>
            Monitor your workspace storage and keep your
            DaniClip Studio files organized.
          </p>

          <div className="storage-local-badge">
            <ShieldCheck size={15} />
            Your files stay on this device
          </div>
        </div>

        <div className="storage-hero-visual">
          <div className="storage-hero-circle circle-one" />
          <div className="storage-hero-circle circle-two" />
          <div className="storage-hero-icon">
            <HardDrive size={42} strokeWidth={1.5} />
          </div>
          <span className="storage-floating-icon floating-one">
            <Database size={17} />
          </span>
          <span className="storage-floating-icon floating-two">
            <FolderOpen size={17} />
          </span>
        </div>
      </section>

      <section className="storage-overview-grid">
        <article className="storage-main-card">
          <div className="storage-card-heading">
            <div>
              <span className="storage-section-label">
                STORAGE OVERVIEW
              </span>
              <h2>Device Storage</h2>
            </div>

            <div className="storage-overview-icon">
              <HardDrive size={19} />
            </div>
          </div>

          <div className="storage-total">
            <strong>--</strong>
            <span>Usage information unavailable</span>
          </div>

          <div className="storage-progress-track">
            <div className="storage-progress-fill" />
          </div>

          <div className="storage-progress-labels">
            <span>Used: --</span>
            <span>Available: --</span>
          </div>

          <div className="storage-overview-footer">
            <div>
              <span className="storage-status-dot" />
              Storage scan not connected
            </div>
            <span>Local device</span>
          </div>
        </article>

        <article className="storage-summary-card">
          <div className="storage-summary-icon">
            <Database size={21} />
          </div>
          <span>Workspace Data</span>
          <strong>--</strong>
          <p>Waiting for storage scan</p>
        </article>

        <article className="storage-summary-card">
          <div className="storage-summary-icon blue">
            <FileVideo size={21} />
          </div>
          <span>Stored Files</span>
          <strong>--</strong>
          <p>File count not available</p>
        </article>
      </section>

      <section className="storage-section">
        <div className="storage-section-heading">
          <div>
            <h2>Storage Breakdown</h2>
            <p>Understand how your workspace data is organized</p>
          </div>

          <span className="storage-section-tag">
            <Database size={14} />
            Local workspace
          </span>
        </div>

        <div className="storage-category-grid">
          {storageCategories.map((category) => {
            const Icon = category.icon

            return (
              <article
                className="storage-category-card"
                key={category.name}
              >
                <div className="storage-category-top">
                  <div
                    className={`storage-category-icon ${category.color}`}
                  >
                    <Icon size={20} />
                  </div>

                  <span className="storage-category-size">
                    {category.size}
                  </span>
                </div>

                <h3>{category.name}</h3>
                <p>{category.description}</p>

                <div className="storage-category-track">
                  <span
                    className={category.color}
                    style={{
                      width: `${category.percentage}%`,
                    }}
                  />
                </div>

                <div className="storage-category-footer">
                  <span>Storage used</span>
                  <strong>{category.percentage}%</strong>
                </div>
              </article>
            )
          })}
        </div>
      </section>

      <section className="storage-section storage-files-section">
        <div className="storage-section-heading">
          <div>
            <h2>Storage Contents</h2>
            <p>Explore the types of files in your workspace</p>
          </div>

          <button
            className="storage-refresh-button"
            type="button"
            onClick={() => setActiveFilter('All Files')}
          >
            <RefreshCw size={15} />
            Reset view
          </button>
        </div>

        <div className="storage-file-toolbar">
          <div className="storage-filter-buttons">
            {filters.map((filter) => (
              <button
                key={filter}
                type="button"
                className={
                  activeFilter === filter ? 'active' : ''
                }
                onClick={() => setActiveFilter(filter)}
              >
                {filter}
              </button>
            ))}
          </div>

          <span className="storage-file-count">
            {visibleCategories.length} categories
          </span>
        </div>

        <div className="storage-file-list">
          {visibleCategories.map((item) => {
            const Icon = item.icon

            return (
              <article
                className="storage-file-row"
                key={item.name}
              >
                <div className="storage-file-icon">
                  <Icon size={20} />
                </div>

                <div className="storage-file-info">
                  <h3>{item.name}</h3>
                  <p>{item.description}</p>
                </div>

                <span className="storage-file-size">
                  Not scanned
                </span>

                <ChevronRight
                  className="storage-file-chevron"
                  size={18}
                />
              </article>
            )
          })}
        </div>
      </section>

      <section className="storage-maintenance-grid">
        <article className="storage-maintenance-card">
          <div className="storage-maintenance-icon">
            <Trash2 size={21} />
          </div>

          <div>
            <h3>Storage Cleanup</h3>
            <p>
              Review unnecessary files and manage workspace
              storage safely.
            </p>
            <span className="storage-coming-soon">
              Cleanup tools coming soon
            </span>
          </div>
        </article>

        <article className="storage-maintenance-card">
          <div className="storage-maintenance-icon backup">
            <ShieldCheck size={21} />
          </div>

          <div>
            <h3>Data Protection</h3>
            <p>
              Your projects and data are designed to remain
              stored locally on your device.
            </p>
            <span className="storage-protection-status">
              <ShieldCheck size={13} />
              Local-first workspace
            </span>
          </div>
        </article>
      </section>

      <footer className="storage-footer-note">
        <div>
          <AlertTriangle size={17} />
        </div>
        <p>
          Storage usage, file counts and cleanup actions are
          not connected yet. No files will be deleted from
          this screen.
        </p>
      </footer>
    </main>
  )
}

export default StorageManager
