
import { useMemo, useState } from 'react'
import { NavLink } from 'react-router'
import {
  Plus,
  ArrowUpRight,
  Layers,
  HardDrive,
  RefreshCw,
  Search,
  X,
  Grid2X2,
  List,
  Play,
} from 'lucide-react'

import useProjects from '../hooks/useProjects'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'
import formatDate from '../utils/formatDate'
import './MyProjects.css'

const filters = [
  { label: 'All Projects', value: 'all' },
  { label: 'Local Videos', value: 'local' },
  { label: 'YouTube', value: 'youtube' },
]

function getSourceLabel(source) {
  if (!source) return 'Unknown source'
  return source.charAt(0).toUpperCase() + source.slice(1)
}

export default function MyProjects() {
  const {
    projects,
    loading,
    error,
    refreshProjects,
  } = useProjects()

  const [search, setSearch] = useState('')
  const [activeFilter, setActiveFilter] = useState('all')
  const [view, setView] = useState('grid')

  const filteredProjects = useMemo(() => {
    return projects.filter((project) => {
      const name = (project.name || '').toLowerCase()
      const source = (project.source_type || '').toLowerCase()
      const query = search.trim().toLowerCase()

      const matchesSearch =
        !query ||
        name.includes(query) ||
        String(project.id).includes(query)

      const matchesFilter =
        activeFilter === 'all' || source === activeFilter

      return matchesSearch && matchesFilter
    })
  }, [projects, search, activeFilter])

  const localCount = projects.filter(
    (project) => project.source_type === 'local'
  ).length

  const youtubeCount = projects.filter(
    (project) => project.source_type === 'youtube'
  ).length

  return (
    <div className="projects-page">
      <section className="projects-hero">
        <div className="projects-hero-copy">
          <div className="projects-eyebrow">
            <span className="eyebrow-line" />
            YOUR CREATIVE LIBRARY
          </div>

          <h1>
            My <span>Projects.</span>
          </h1>

          <p>
            Every video, every idea, every creation — all in one
            workspace.
          </p>
        </div>

        <NavLink to="/new-project" className="projects-create-button">
          <Plus size={18} />
          <span>New Project</span>
          <ArrowUpRight size={16} />
        </NavLink>
      </section>

      <section className="projects-stats">
        <article className="project-stat-card stat-total">
          <div className="stat-topline">
            <Layers size={18} className="stat-icon" />
            <span className="stat-caption">YOUR WORKSPACE</span>
          </div>
          <strong>{projects.length}</strong>
          <span className="stat-description">Total projects</span>
        </article>

        <article className="project-stat-card">
          <div className="stat-topline">
            <HardDrive size={18} className="stat-icon local-icon" />
            <span className="stat-caption">ON THIS DEVICE</span>
          </div>
          <strong>{localCount}</strong>
          <span className="stat-description">Local video projects</span>
        </article>

        <article className="project-stat-card">
          <div className="stat-topline">
            <Play size={18} className="stat-icon youtube-icon" />
            <span className="stat-caption">ONLINE SOURCES</span>
          </div>
          <strong>{youtubeCount}</strong>
          <span className="stat-description">YouTube projects</span>
        </article>
      </section>

      <section className="projects-library">
        <div className="library-heading">
          <div>
            <span className="library-kicker">PROJECT LIBRARY</span>
            <h2>Your creations</h2>
            <p>
              Browse, search and organize your saved video projects.
            </p>
          </div>

          <button
            type="button"
            className="projects-refresh-button"
            onClick={refreshProjects}
            disabled={loading}
          >
            <RefreshCw
              size={16}
              className={loading ? 'refresh-spinning' : ''}
            />
            Refresh
          </button>
        </div>

        <div className="projects-toolbar">
          <div className="project-search">
            <Search size={18} className="search-icon" />

            <input
              type="search"
              placeholder="Search projects by name or ID..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              aria-label="Search projects"
            />

            {search && (
              <button
                type="button"
                className="clear-search"
                onClick={() => setSearch('')}
                aria-label="Clear search"
              >
                <X size={16} />
              </button>
            )}
          </div>

          <div className="project-view-controls">
            <button
              type="button"
              className={view === 'grid' ? 'view-active' : ''}
              onClick={() => setView('grid')}
              aria-label="Grid view"
              title="Grid view"
            >
              <Grid2X2 size={17} />
            </button>

            <button
              type="button"
              className={view === 'list' ? 'view-active' : ''}
              onClick={() => setView('list')}
              aria-label="List view"
              title="List view"
            >
              <List size={18} />
            </button>
          </div>
        </div>

        <div className="projects-filter-row">
          <div className="project-filter-tabs">
            {filters.map((filter) => (
              <button
                type="button"
                key={filter.value}
                className={
                  activeFilter === filter.value ? 'filter-active' : ''
                }
                onClick={() => setActiveFilter(filter.value)}
              >
                {filter.label}

                {filter.value === 'all' && (
                  <span>{projects.length}</span>
                )}
              </button>
            ))}
          </div>

          <span className="projects-result-count">
            {filteredProjects.length} of {projects.length} projects
          </span>
        </div>

        {loading && (
          <div className="projects-loading">
            <div className="loading-orbit" />
            <strong>Loading your creative workspace...</strong>
            <span>Fetching your saved projects</span>
          </div>
        )}

        {!loading && error && (
          <div className="projects-error">
            <span>!</span>
            <div>
              <strong>Unable to load projects</strong>
              <p>{error}</p>
            </div>
            <button type="button" onClick={refreshProjects}>
              Try again
            </button>
          </div>
        )}

        {!loading && !error && projects.length === 0 && (
          <div className="projects-empty">
            <EmptyState
              title="Your creative journey starts here"
              description="Create your first project and your saved videos will appear in this library."
              action={
                <NavLink
                  to="/new-project"
                  className="projects-create-button"
                >
                  <Plus size={17} />
                  Create Your First Project
                </NavLink>
              }
            />
          </div>
        )}

        {!loading &&
          !error &&
          projects.length > 0 &&
          filteredProjects.length === 0 && (
            <div className="projects-no-results">
              <Search size={22} />
              <strong>No matching projects</strong>
              <p>Try another search or change the selected filter.</p>

              <button
                type="button"
                onClick={() => {
                  setSearch('')
                  setActiveFilter('all')
                }}
              >
                Clear filters
              </button>
            </div>
          )}

        {!loading && !error && filteredProjects.length > 0 && (
          <div
            className={`projects-grid ${
              view === 'list' ? 'projects-list-view' : ''
            }`}
          >
            {filteredProjects.map((project) => {
              const source = (project.source_type || '').toLowerCase()
              const isYoutube = source === 'youtube'

              return (
                <NavLink
                  to={`/projects/${project.id}`}
                  className="premium-project-card"
                  key={project.id}
                  aria-label={`Open project ${project.name || project.id}`}
                >
                  <div
                    className={`project-artwork ${
                      isYoutube ? 'artwork-youtube' : 'artwork-local'
                    }`}
                  >
                    <div className="artwork-glow" />

                    <div className="artwork-top">
                      <span className="artwork-brand">
                        DANICLIP STUDIO
                      </span>
                      <span className="artwork-id">
                        PROJECT #{project.id}
                      </span>
                    </div>

                    <div className="artwork-center">
                      <span className="artwork-symbol">
                        {isYoutube ? (
                          <Play size={27} fill="currentColor" />
                        ) : (
                          <HardDrive size={27} />
                        )}
                      </span>

                      <span className="artwork-source">
                        {getSourceLabel(project.source_type)}
                      </span>
                    </div>

                    <div className="artwork-bottom">
                      <span>YOUR CREATIVE WORKSPACE</span>
                      <span>
                        DC / {String(project.id).padStart(3, '0')}
                      </span>
                    </div>
                  </div>

                  <div className="project-card-body">
                    <div className="project-card-meta">
                      <span
                        className={`source-pill ${
                          isYoutube ? 'source-youtube' : 'source-local'
                        }`}
                      >
                        <span />
                        {getSourceLabel(project.source_type)}
                      </span>

                      <StatusBadge status={project.status} />
                    </div>

                    <h3>
                      {project.name || `Project ${project.id}`}
                    </h3>

                    <div className="project-card-footer">
                      <div className="project-date">
                        <span>CREATED</span>
                        <strong>
                          {formatDate(project.created_at)}
                        </strong>
                      </div>

                      <span className="project-card-id">
                        ID #{project.id}
                      </span>
                    </div>
                  </div>
                </NavLink>
              )
            })}
          </div>
        )}
      </section>

      <div className="projects-bottom-note">
        <span className="privacy-dot" />
        Your projects are stored locally on this device.
      </div>
    </div>
  )
}
