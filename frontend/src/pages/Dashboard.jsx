
import { NavLink } from 'react-router'
import {
  ArrowRight,
  Clapperboard,
  FolderKanban,
  HardDrive,
  Plus,
  Scissors,
  Sparkles,
  Video,
  Zap,
} from 'lucide-react'

import useProjects from '../hooks/useProjects'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'
import formatDate from '../utils/formatDate'
import './Dashboard.css'

export default function Dashboard() {
  const { projects, loading, error } = useProjects()

  return (
    <div className="dashboard-page">
      <section className="dashboard-welcome">
        <div>
          <span className="dashboard-eyebrow">
            YOUR CREATIVE WORKSPACE
          </span>

          <h1>
            Welcome to your studio<span>.</span>
          </h1>

          <p>
            Turn your long videos into engaging short-form content.
          </p>
        </div>

        <NavLink to="/new-project" className="dashboard-primary-button">
          <Plus size={18} />
          Create New Project
        </NavLink>
      </section>

      <section className="dashboard-hero">
        <div className="dashboard-hero-glow" />

        <div className="dashboard-hero-content">
          <span className="dashboard-hero-label">
            <Sparkles size={14} />
            DANICLIP STUDIO
          </span>

          <h2>
            Your videos.
            <br />
            Your creativity.
            <br />
            <span>Powered by AI.</span>
          </h2>

          <p>
            Start with a video, discover its best moments,
            customize captions and create clips ready to share.
          </p>

          <NavLink to="/new-project" className="dashboard-hero-button">
            Start Creating
            <ArrowRight size={17} />
          </NavLink>
        </div>

        <div className="dashboard-hero-visual" aria-hidden="true">
          <div className="dashboard-visual-orbit dashboard-orbit-one" />
          <div className="dashboard-visual-orbit dashboard-orbit-two" />

          <div className="dashboard-visual-core">
            <Clapperboard size={55} strokeWidth={1.3} />
            <span>DC STUDIO</span>
          </div>

          <div className="dashboard-floating-icon dashboard-float-one">
            <Sparkles size={23} />
          </div>

          <div className="dashboard-floating-icon dashboard-float-two">
            <Video size={22} />
          </div>

          <div className="dashboard-floating-icon dashboard-float-three">
            <Scissors size={22} />
          </div>
        </div>

        <div className="dashboard-hero-bottom">
          <span>CREATE</span>
          <span>EDIT</span>
          <span>EXPORT</span>
        </div>
      </section>

      <section className="dashboard-stat-grid">
        <div className="dashboard-stat-card">
          <div className="dashboard-stat-top">
            <div className="dashboard-stat-icon purple">
              <FolderKanban size={21} />
            </div>
            <span className="dashboard-stat-tag">WORKSPACE</span>
          </div>

          <div className="dashboard-stat-label">Total Projects</div>

          <div className="dashboard-stat-value">
            {loading ? '...' : error ? '—' : projects.length}
          </div>

          <div className="dashboard-stat-note">
            Saved in your workspace
          </div>
        </div>

        <div className="dashboard-stat-card">
          <div className="dashboard-stat-top">
            <div className="dashboard-stat-icon blue">
              <Zap size={21} />
            </div>
            <span className="dashboard-stat-tag">PROCESSING</span>
          </div>

          <div className="dashboard-stat-label">Workspace Mode</div>

          <div className="dashboard-stat-value dashboard-stat-text">
            Offline First
          </div>

          <div className="dashboard-stat-note">
            Local processing by default
          </div>
        </div>

        <div className="dashboard-stat-card">
          <div className="dashboard-stat-top">
            <div className="dashboard-stat-icon green">
              <HardDrive size={21} />
            </div>
            <span className="dashboard-stat-tag">STORAGE</span>
          </div>

          <div className="dashboard-stat-label">Data Storage</div>

          <div className="dashboard-stat-value dashboard-stat-text">
            Local
          </div>

          <div className="dashboard-stat-note">
            Your projects stay on your device
          </div>
        </div>
      </section>

      <section className="dashboard-recent-panel">
        <div className="dashboard-section-heading">
          <div>
            <span className="dashboard-section-eyebrow">
              YOUR WORKSPACE
            </span>
            <h2>Recent Projects</h2>
            <p>Your latest video projects</p>
          </div>

          <NavLink to="/projects" className="dashboard-text-link">
            View all projects
            <ArrowRight size={16} />
          </NavLink>
        </div>

        {loading && (
          <div className="dashboard-loading">
            <div className="dashboard-loader" />
            Loading your projects...
          </div>
        )}

        {!loading && error && (
          <div className="dashboard-error">
            <strong>Unable to load projects</strong>
            <p>{error}</p>
          </div>
        )}

        {!loading && !error && projects.length === 0 && (
          <EmptyState
            title="Your workspace is ready"
            description="Create your first project and it will appear here."
            action={
              <NavLink to="/new-project" className="secondary-button">
                Create a project
              </NavLink>
            }
          />
        )}

        {!loading && !error && projects.length > 0 && (
          <div className="dashboard-project-list">
            {projects.slice(0, 5).map((project) => (
              <NavLink
                to={`/projects/${project.id}`}
                className="dashboard-project-row"
                key={project.id}
              >
                <div className="dashboard-project-icon">
                  <Video size={21} />
                </div>

                <div className="dashboard-project-info">
                  <strong>
                    {project.name || `Project ${project.id}`}
                  </strong>

                  <span>
                    {project.source_type || 'Video project'}
                    {' · '}
                    {formatDate(project.created_at)}
                  </span>
                </div>

                <StatusBadge status={project.status} />
              </NavLink>
            ))}
          </div>
        )}
      </section>

      <section className="dashboard-quick-section">
        <div className="dashboard-section-heading">
          <div>
            <span className="dashboard-section-eyebrow">
              GET STARTED
            </span>
            <h2>Quick Actions</h2>
            <p>Jump straight into your workflow</p>
          </div>
        </div>

        <div className="dashboard-quick-grid">
          <NavLink to="/new-project" className="dashboard-quick-card">
            <div className="dashboard-quick-icon purple">
              <Plus size={23} />
            </div>

            <div>
              <strong>New Project</strong>
              <span>Import a video or paste a source URL</span>
            </div>

            <ArrowRight className="dashboard-quick-arrow" size={18} />
          </NavLink>

          <NavLink to="/projects" className="dashboard-quick-card">
            <div className="dashboard-quick-icon blue">
              <FolderKanban size={23} />
            </div>

            <div>
              <strong>My Projects</strong>
              <span>Open your source videos and generated clips</span>
            </div>

            <ArrowRight className="dashboard-quick-arrow" size={18} />
          </NavLink>

          <NavLink to="/editor" className="dashboard-quick-card">
            <div className="dashboard-quick-icon green">
              <Clapperboard size={23} />
            </div>

            <div>
              <strong>Manual Editor</strong>
              <span>Work on your video timeline</span>
            </div>

            <ArrowRight className="dashboard-quick-arrow" size={18} />
          </NavLink>
        </div>
      </section>
    </div>
  )
}
