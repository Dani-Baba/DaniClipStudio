
import { useEffect, useState } from 'react'
import { NavLink, Routes, Route } from 'react-router'

import {
  getBackendStatus,
  getProjects,
} from './services/api'

const navigation = [
  { name: 'Dashboard', path: '/', icon: 'H' },
  { name: 'New Project', path: '/new-project', icon: '+' },
  { name: 'AI Viral Clips', path: '/ai-viral-clips', icon: '*' },
  { name: 'Manual Video Editor', path: '/editor', icon: 'E' },
  { name: 'My Projects', path: '/projects', icon: 'P' },
  { name: 'Clip Library', path: '/clip-library', icon: 'L' },
  { name: 'Activity History', path: '/activity', icon: 'A' },
  { name: 'Storage Manager', path: '/storage', icon: 'S' },
  { name: 'Settings', path: '/settings', icon: 'G' },
  { name: 'Help & Support', path: '/help', icon: '?' },
]

function formatDate(dateValue) {
  if (!dateValue) return 'Date unavailable'

  const date = new Date(dateValue)

  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }

  return date.toLocaleDateString()
}

function getStatusStyle(status) {
  switch (status?.toLowerCase()) {
    case 'completed':
      return 'border-green-400/20 bg-green-400/10 text-green-300'
    case 'processing':
      return 'border-blue-400/20 bg-blue-400/10 text-blue-300'
    case 'failed':
      return 'border-red-400/20 bg-red-400/10 text-red-300'
    default:
      return 'border-violet-400/20 bg-violet-400/10 text-violet-300'
  }
}

function Page({ title, description }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/3 p-8">
      <p className="mb-2 text-sm text-violet-400">DaniClip Studio</p>
      <h2 className="text-3xl font-semibold text-white">{title}</h2>
      <p className="mt-3 text-gray-400">{description}</p>

      <div className="mt-8 rounded-xl border border-dashed border-white/15 p-8 text-center text-gray-500">
        This section is under development.
      </div>
    </div>
  )
}

function Dashboard() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let isMounted = true

    async function loadProjects() {
      try {
        const data = await getProjects()

        if (isMounted) {
          setProjects(Array.isArray(data) ? data : [])
          setError('')
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || 'Could not load projects.')
        }
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    loadProjects()

    return () => {
      isMounted = false
    }
  }, [])

  const recentProjects = projects.slice(0, 5)

  return (
    <div className="space-y-6">
      <section>
        <p className="text-sm text-violet-400">DaniClip Studio</p>
        <h2 className="mt-1 text-3xl font-semibold">Dashboard</h2>
        <p className="mt-2 text-gray-400">
          Your AI-powered video creation workspace.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-2xl border border-white/10 bg-white/3 p-5">
          <p className="text-sm text-gray-400">Total Projects</p>
          <p className="mt-3 text-3xl font-semibold">
            {loading ? '...' : error ? '—' : projects.length}
          </p>
          <p className="mt-2 text-xs text-gray-500">
            Projects saved in your local database
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/3 p-5">
          <p className="text-sm text-gray-400">Workspace</p>
          <p className="mt-3 text-2xl font-semibold">Local</p>
          <p className="mt-2 text-xs text-gray-500">
            Your data stays on your device
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/3 p-5">
          <p className="text-sm text-gray-400">Project Storage</p>
          <p className="mt-3 text-2xl font-semibold">SQLite</p>
          <p className="mt-2 text-xs text-gray-500">
            Local database connected
          </p>
        </div>
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/3 p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold">Recent Projects</h3>
            <p className="mt-1 text-sm text-gray-400">
              Your latest saved video projects
            </p>
          </div>

          <NavLink
            to="/projects"
            className="text-sm text-violet-400 transition hover:text-violet-300"
          >
            View All
          </NavLink>
        </div>

        {loading && (
          <div className="py-10 text-center text-gray-400">
            Loading your projects...
          </div>
        )}

        {!loading && error && (
          <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-5">
            <p className="text-sm text-red-400">{error}</p>
          </div>
        )}

        {!loading && !error && projects.length === 0 && (
          <div className="rounded-xl border border-dashed border-white/15 p-10 text-center">
            <p className="text-gray-300">No projects found yet.</p>
            <p className="mt-2 text-sm text-gray-500">
              Your saved projects will appear here.
            </p>
          </div>
        )}

        {!loading && !error && recentProjects.length > 0 && (
          <div className="space-y-3">
            {recentProjects.map((project) => (
              <div
                key={project.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/10 bg-white/2 p-4"
              >
                <div className="min-w-0">
                  <h4 className="truncate font-medium text-white">
                    {project.name}
                  </h4>
                  <p className="mt-1 text-sm text-gray-500">
                    {project.source_type || 'Source not specified'}
                    {' | '}
                    {formatDate(project.created_at)}
                  </p>
                </div>

                <span className={`rounded-full border px-3 py-1 text-xs ${getStatusStyle(project.status)}`}>
                  {project.status || 'Unknown'}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function MyProjects() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadProjects() {
    try {
      const data = await getProjects()
      setProjects(Array.isArray(data) ? data : [])
      setError('')
    } catch (err) {
      setError(err.message || 'Could not load your projects.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let isMounted = true

    async function fetchProjects() {
      try {
        const data = await getProjects()

        if (isMounted) {
          setProjects(Array.isArray(data) ? data : [])
          setError('')
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || 'Could not load your projects.')
        }
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    fetchProjects()

    return () => {
      isMounted = false
    }
  }, [])

  async function refreshProjects() {
    setLoading(true)
    await loadProjects()
  }

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm text-violet-400">DaniClip Studio</p>
          <h2 className="mt-1 text-3xl font-semibold">My Projects</h2>
          <p className="mt-2 text-gray-400">
            View and manage your saved video projects.
          </p>
        </div>

        <button
          onClick={refreshProjects}
          disabled={loading}
          className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm text-gray-200 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? 'Loading...' : 'Refresh Projects'}
        </button>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-white/10 bg-white/3 p-5">
          <p className="text-sm text-gray-400">Total Projects</p>
          <p className="mt-3 text-3xl font-semibold">
            {loading ? '...' : error ? '—' : projects.length}
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/3 p-5">
          <p className="text-sm text-gray-400">Storage</p>
          <p className="mt-3 text-2xl font-semibold">Local SQLite</p>
        </div>
      </section>

      {loading && (
        <div className="rounded-2xl border border-white/10 bg-white/3 p-12 text-center text-gray-400">
          Loading your saved projects...
        </div>
      )}

      {!loading && error && (
        <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-6">
          <h3 className="font-medium text-red-400">
            Unable to load projects
          </h3>
          <p className="mt-2 text-sm text-gray-400">{error}</p>
          <button
            onClick={refreshProjects}
            className="mt-4 rounded-lg bg-red-500/10 px-4 py-2 text-sm text-red-300 hover:bg-red-500/20"
          >
            Try Again
          </button>
        </div>
      )}

      {!loading && !error && projects.length === 0 && (
        <div className="rounded-2xl border border-dashed border-white/15 bg-white/2 p-12 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-500/10 text-2xl text-violet-300">
            +
          </div>
          <h3 className="text-lg font-semibold">No projects yet</h3>
          <p className="mt-2 text-sm text-gray-400">
            Your saved video projects will appear here.
          </p>
          <NavLink
            to="/new-project"
            className="mt-5 inline-block rounded-xl bg-violet-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-violet-500"
          >
            Create Your First Project
          </NavLink>
        </div>
      )}

      {!loading && !error && projects.length > 0 && (
        <section className="overflow-hidden rounded-2xl border border-white/10 bg-white/3">
          <div className="border-b border-white/10 px-6 py-5">
            <h3 className="font-semibold">Saved Projects</h3>
            <p className="mt-1 text-sm text-gray-400">
              {projects.length} project(s) in your local database
            </p>
          </div>

          <div className="divide-y divide-white/10">
            {projects.map((project) => (
              <div
                key={project.id}
                className="flex flex-col gap-4 p-5 transition hover:bg-white/2 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="flex min-w-0 items-start gap-4">
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-violet-400/20 bg-violet-400/10 text-lg font-semibold text-violet-300">
                    P
                  </div>

                  <div className="min-w-0">
                    <h4 className="truncate font-medium text-white">
                      {project.name}
                    </h4>
                    <p className="mt-1 text-sm text-gray-400">
                      {project.description || 'No description added'}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
                      <span>Project ID: {project.id}</span>
                      <span>
                        Source: {project.source_type || 'Not specified'}
                      </span>
                      <span>
                        Created: {formatDate(project.created_at)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 items-center sm:justify-end">
                  <span className={`rounded-full border px-3 py-1.5 text-xs ${getStatusStyle(project.status)}`}>
                    {project.status || 'Unknown'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

function App() {
  const [backendStatus, setBackendStatus] = useState('Connecting...')
  const [backendMessage, setBackendMessage] = useState('')

  useEffect(() => {
    let isMounted = true

    async function checkBackend() {
      try {
        const data = await getBackendStatus()

        if (isMounted) {
          setBackendStatus(data.status)
          setBackendMessage(data.message)
        }
      } catch {
        if (isMounted) {
          setBackendStatus('Connection failed')
          setBackendMessage('Could not connect to the backend.')
        }
      }
    }

    checkBackend()

    return () => {
      isMounted = false
    }
  }, [])

  const isConnected = backendStatus === 'running'

  return (
    <div className="flex min-h-screen bg-[#09090f] text-white">
      <aside className="hidden w-64 shrink-0 border-r border-white/10 bg-[#101019] p-5 md:flex md:flex-col">
        <div className="mb-10">
          <h1 className="text-xl font-bold tracking-tight">
            DaniClip <span className="text-violet-400">Studio</span>
          </h1>
          <p className="mt-1 text-xs text-gray-500">
            AI Video Creation Studio
          </p>
        </div>

        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-gray-500">
          Workspace
        </p>

        <nav className="flex flex-col gap-1">
          {navigation.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition ${
                  isActive
                    ? 'bg-violet-500/15 text-violet-300'
                    : 'text-gray-400 hover:bg-white/5 hover:text-white'
                }`
              }
            >
              <span className="w-5 text-center text-sm font-semibold">
                {item.icon}
              </span>
              {item.name}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto border-t border-white/10 pt-5">
          <p className="text-xs text-gray-500">Created by</p>
          <p className="mt-1 text-sm font-medium text-gray-300">
            Danish AI Automation & Software Engineer
          </p>
        </div>
      </aside>

      <main className="min-w-0 flex-1 p-6 md:p-10">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm text-gray-400">
              Your creative workspace
            </p>
            <h2 className="mt-1 text-2xl font-semibold">
              Welcome to DaniClip Studio
            </h2>
          </div>

          <div className="rounded-full border border-white/10 px-4 py-2 text-sm text-gray-300">
            Local Workspace
          </div>
        </header>

        <div className="mb-6 flex flex-wrap items-center gap-3 rounded-xl border border-white/10 bg-white/3 p-4">
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              isConnected
                ? 'bg-green-500'
                : backendStatus === 'Connecting...'
                  ? 'bg-yellow-500'
                  : 'bg-red-500'
            }`}
          />

          <div>
            <p className="text-sm font-medium">
              Backend: {backendStatus}
            </p>
            <p className="text-xs text-gray-400">
              {backendMessage}
            </p>
          </div>
        </div>

        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/projects" element={<MyProjects />} />

          <Route
            path="/new-project"
            element={
              <Page
                title="New Project"
                description="Start a new video project."
              />
            }
          />

          <Route
            path="/ai-viral-clips"
            element={
              <Page
                title="AI Viral Clips"
                description="Discover interesting moments automatically."
              />
            }
          />

          <Route
            path="/editor"
            element={
              <Page
                title="Manual Video Editor"
                description="Edit your videos and clips."
              />
            }
          />

          <Route
            path="/clip-library"
            element={
              <Page
                title="Clip Library"
                description="Review and manage generated clips."
              />
            }
          />

          <Route
            path="/activity"
            element={
              <Page
                title="Activity History"
                description="View your processing history."
              />
            }
          />

          <Route
            path="/storage"
            element={
              <Page
                title="Storage Manager"
                description="Manage project storage and backups."
              />
            }
          />

          <Route
            path="/settings"
            element={
              <Page
                title="Settings"
                description="Configure your application."
              />
            }
          />

          <Route
            path="/help"
            element={
              <Page
                title="Help & Support"
                description="Get help with DaniClip Studio."
              />
            }
          />

          <Route
            path="*"
            element={
              <Page
                title="Page Not Found"
                description="The requested page does not exist."
              />
            }
          />
        </Routes>
      </main>
    </div>
  )
}

export default App
