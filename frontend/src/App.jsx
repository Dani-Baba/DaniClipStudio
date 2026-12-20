
import { useEffect, useState } from 'react'
import { Routes, Route, Navigate } from 'react-router'

import Dashboard from './pages/Dashboard'
import MyProjects from './pages/MyProjects'
import ProjectDetails from './pages/ProjectDetails'
import NewProject from './pages/NewProject'
import ProcessingWorkspace from './pages/ProcessingWorkspace'
import ManualVideoEditor from './pages/ManualVideoEditor'
import ClipLibrary from './pages/ClipLibrary'
import ActivityHistory from './pages/ActivityHistory'
import StorageManager from './pages/StorageManager'
import Settings from './pages/Settings'
import HelpSupport from './pages/HelpSupport'
import PlaceholderPage from './components/PlaceholderPage'
import MainLayout from './layouts/MainLayout'

import { getBackendStatus } from './services/api'

import './styles/globals.css'

function App() {
  const [backendStatus, setBackendStatus] = useState('Connecting...')
  const [backendMessage, setBackendMessage] = useState('')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem('daniclip-sidebar-collapsed') === 'true'
  )

  useEffect(() => {
    localStorage.setItem(
      'daniclip-sidebar-collapsed',
      String(sidebarCollapsed)
    )
  }, [sidebarCollapsed])

  useEffect(() => {
    let active = true

    getBackendStatus()
      .then((data) => {
        if (!active) return

        setBackendStatus(data.status || 'Unknown')
        setBackendMessage(data.message || 'Backend response received.')
      })
      .catch((err) => {
        if (!active) return

        setBackendStatus('Connection failed')
        setBackendMessage(
          err.message || 'Could not connect to backend.'
        )
      })

    return () => {
      active = false
    }
  }, [])

  const connected = backendStatus.toLowerCase() === 'running'

  function closeMobileMenu() {
    setMobileMenuOpen(false)
  }

  function openMobileMenu() {
    setMobileMenuOpen(true)
  }

  function toggleDesktopSidebar() {
    setSidebarCollapsed((current) => !current)
  }

  return (
    <MainLayout
      mobileMenuOpen={mobileMenuOpen}
      closeMobileMenu={closeMobileMenu}
      openMobileMenu={openMobileMenu}
      backendStatus={backendStatus}
      backendMessage={backendMessage}
      connected={connected}
      sidebarCollapsed={sidebarCollapsed}
      toggleDesktopSidebar={toggleDesktopSidebar}
    >
      <Routes>
        <Route path="/" element={<Dashboard />} />

        {/* Projects */}
        <Route path="/projects" element={<MyProjects />} />
        <Route
          path="/projects/:projectId"
          element={<ProjectDetails />}
        />
        <Route
          path="/projects/:projectId/processing"
          element={<ProcessingWorkspace />}
        />

        {/* Project Editing */}
        <Route
          path="/projects/:projectId/edit"
          element={
            <PlaceholderPage
              title="Edit Project"
              description="Project editing page is coming next."
            />
          }
        />

        {/* Project Generation Settings */}
        <Route
          path="/projects/:projectId/settings"
          element={
            <PlaceholderPage
              title="Generation Settings"
              description="Project generation settings page is coming next."
            />
          }
        />

        {/* Main Workspace */}
        <Route path="/new-project" element={<NewProject />} />

        {/* Legacy route */}
        <Route
          path="/ai-viral-clips"
          element={<Navigate to="/new-project" replace />}
        />

        <Route path="/editor" element={<ManualVideoEditor />} />

        {/* Library */}
        <Route path="/clip-library" element={<ClipLibrary />} />
        <Route path="/activity" element={<ActivityHistory />} />

        {/* Preferences */}
        <Route path="/storage" element={<StorageManager />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/help" element={<HelpSupport />} />

        <Route
          path="*"
          element={
            <PlaceholderPage
              title="Page Not Found"
              description="The requested page does not exist."
            />
          }
        />
      </Routes>
    </MainLayout>
  )
}

export default App
