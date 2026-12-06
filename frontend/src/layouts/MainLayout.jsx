
import Sidebar from '../components/Sidebar'
import Header from '../components/Header'

export default function MainLayout({
  children,
  mobileMenuOpen,
  closeMobileMenu,
  openMobileMenu,
  backendStatus,
  backendMessage,
  connected,
  sidebarCollapsed,
  toggleDesktopSidebar,
}) {
  return (
    <div className={`app-shell dc-app-shell ${sidebarCollapsed ? 'dc-sidebar-collapsed' : ''}`}>
      <Sidebar
        mobileMenuOpen={mobileMenuOpen}
        closeMobileMenu={closeMobileMenu}
      />

      <div className="main-area">
        <Header
          backendStatus={backendStatus}
          backendMessage={backendMessage}
          connected={connected}
          onOpenMenu={openMobileMenu}
          onToggleSidebar={toggleDesktopSidebar}
          sidebarCollapsed={sidebarCollapsed}
        />

        <main className="main-content">
          {children}

          <footer className="app-footer">
            <span>DaniClip Studio</span>
            <span>Local-first video creation</span>
          </footer>
        </main>
      </div>
    </div>
  )
}
