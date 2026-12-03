
import { useEffect, useState } from 'react'
import { NavLink, Routes, Route } from 'react-router'

const navigation = [
  { name: 'Dashboard', path: '/', icon: '⌂' },
  { name: 'New Project', path: '/new-project', icon: '+' },
  { name: 'AI Viral Clips', path: '/ai-viral-clips', icon: '✦' },
  { name: 'Manual Video Editor', path: '/editor', icon: '▤' },
  { name: 'My Projects', path: '/projects', icon: '▣' },
  { name: 'Clip Library', path: '/clip-library', icon: '▧' },
  { name: 'Activity History', path: '/activity', icon: '◷' },
  { name: 'Storage Manager', path: '/storage', icon: '▤' },
  { name: 'Settings', path: '/settings', icon: '⚙' },
  { name: 'Help & Support', path: '/help', icon: '?' },
]

function Page({ title, description }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-8">
      <p className="mb-2 text-sm text-violet-400">DaniClip Studio</p>
      <h2 className="text-3xl font-semibold text-white">{title}</h2>
      <p className="mt-3 text-gray-400">{description}</p>
      <div className="mt-8 rounded-xl border border-dashed border-white/15 p-8 text-center text-gray-500">
        This section is under development.
      </div>
    </div>
  )
}

function App() {
  const [backendStatus, setBackendStatus] = useState('Connecting...')
  const [backendMessage, setBackendMessage] = useState('')

  useEffect(() => {
    fetch('/api/')
      .then((response) => {
        if (!response.ok) {
          throw new Error('Backend request failed')
        }
        return response.json()
      })
      .then((data) => {
        setBackendStatus(data.status)
        setBackendMessage(data.message)
      })
      .catch(() => {
        setBackendStatus('Connection failed')
        setBackendMessage('Could not connect to the backend.')
      })
  }, [])

  const isConnected = backendStatus === 'running'

  return (
    <div className="flex min-h-screen bg-[#09090f] text-white">
      <aside className="hidden w-64 shrink-0 border-r border-white/10 bg-[#101019] p-5 md:flex md:flex-col">
        <div className="mb-10">
          <h1 className="text-xl font-bold tracking-tight">
            DaniClip <span className="text-violet-400">Studio</span>
          </h1>
          <p className="mt-1 text-xs text-gray-500">AI Video Creation Studio</p>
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
              <span className="w-5 text-center text-lg">{item.icon}</span>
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
        <header className="mb-10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm text-gray-400">Your creative workspace</p>
            <h2 className="mt-1 text-2xl font-semibold">
              Welcome to DaniClip Studio
            </h2>
          </div>

          <div className="rounded-full border border-white/10 px-4 py-2 text-sm text-gray-300">
            Local Workspace
          </div>
        </header>

        <div className="mb-6 flex flex-wrap items-center gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-4">
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              isConnected ? 'bg-green-500' :
              backendStatus === 'Connecting...' ? 'bg-yellow-500' :
              'bg-red-500'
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
          <Route
            path="/"
            element={
              <Page
                title="Dashboard"
                description="Your AI-powered video creation workspace."
              />
            }
          />
          <Route path="/new-project" element={<Page title="New Project" description="Start a new video project." />} />
          <Route path="/ai-viral-clips" element={<Page title="AI Viral Clips" description="Discover interesting moments automatically." />} />
          <Route path="/editor" element={<Page title="Manual Video Editor" description="Edit your videos and clips." />} />
          <Route path="/projects" element={<Page title="My Projects" description="Manage your saved projects." />} />
          <Route path="/clip-library" element={<Page title="Clip Library" description="Review and manage generated clips." />} />
          <Route path="/activity" element={<Page title="Activity History" description="View your processing history." />} />
          <Route path="/storage" element={<Page title="Storage Manager" description="Manage project storage and backups." />} />
          <Route path="/settings" element={<Page title="Settings" description="Configure your application." />} />
          <Route path="/help" element={<Page title="Help & Support" description="Get help with DaniClip Studio." />} />
          <Route path="*" element={<Page title="Page Not Found" description="The requested page does not exist." />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
