
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import {
  ArrowLeft,
  CalendarDays,
  Clock3,
  FileVideo,
  FolderOpen,
  Globe,
  HardDrive,
  Pencil,
  RefreshCw,
  Settings2,
  Trash2,
  AlertCircle,
  ShieldCheck,
} from 'lucide-react'

import { deleteProject, getProject } from '../services/api'
import StatusBadge from '../components/StatusBadge'
import formatDate from '../utils/formatDate'
import './ProjectDetails.css'

function getSourceLabel(source) {
  if (!source) return 'Unknown source'

  return source.charAt(0).toUpperCase() + source.slice(1)
}

export default function ProjectDetails() {
  const { projectId } = useParams()
  const navigate = useNavigate()

  const [project, setProject] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  async function loadProject() {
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
  }

  useEffect(() => {
    let active = true

    async function fetchProject() {
      try {
        const data = await getProject(projectId)

        if (active) {
          setProject(data)
          setError('')
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Could not load project details.')
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    setLoading(true)
    fetchProject()

    return () => {
      active = false
    }
  }, [projectId])

  async function handleDeleteProject() {
    setDeleting(true)
    setDeleteError('')

    try {
      await deleteProject(projectId)
      navigate('/projects', { replace: true })
    } catch (err) {
      setDeleteError(
        err.message || 'Could not delete this project.'
      )
      setDeleting(false)
    }
  }

  const isYoutube = project?.source_type === 'youtube'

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
            Manage your project information and generation preferences.
          </p>

          <div className="details-hero-meta">
            <span>PROJECT #{project.id}</span>
            <StatusBadge status={project.status} />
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
        <Link
          to={`/projects/${project.id}/edit`}
          className="details-action-card"
        >
          <span className="details-action-icon edit">
            <Pencil size={19} />
          </span>
          <span>
            <strong>Edit Project</strong>
            <small>Change project name and description</small>
          </span>
        </Link>

        <Link
          to={`/projects/${project.id}/settings`}
          className="details-action-card"
        >
          <span className="details-action-icon settings">
            <Settings2 size={20} />
          </span>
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
          <span className="details-action-icon danger">
            <Trash2 size={19} />
          </span>
          <span>
            <strong>Delete Project</strong>
            <small>Remove project and related database records</small>
          </span>
        </button>
      </section>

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
            <strong>{getSourceLabel(project.status)}</strong>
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
            {project.source_url ||
              project.source_path ||
              'No source location available.'}
          </p>
        </div>
      </section>

      <div className="details-privacy-note">
        <ShieldCheck size={17} />
        Project information is managed locally by DaniClip Studio.
      </div>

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
            <div className="delete-modal-icon">
              <Trash2 size={25} />
            </div>

            <h2 id="delete-project-title">Delete this project?</h2>

            <p>
              You are about to delete{' '}
              <strong>{project.name}</strong> and its related database
              records.
            </p>

            <div className="delete-warning">
              Original video files and generated files will not be
              deleted. This action cannot be undone.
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
