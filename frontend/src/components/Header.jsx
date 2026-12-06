
import {
  Menu,
  MonitorCheck,
  CircleUserRound,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'

export default function Header({
  backendStatus,
  backendMessage,
  connected,
  onOpenMenu,
  onToggleSidebar,
  sidebarCollapsed,
}) {
  return (
    <header className="dc-topbar">
      <div className="dc-topbar-left">
        <button
          className="dc-desktop-sidebar-toggle"
          onClick={onToggleSidebar}
          aria-label={sidebarCollapsed ? 'Show sidebar' : 'Hide sidebar'}
          title={sidebarCollapsed ? 'Show sidebar' : 'Hide sidebar'}
        >
          {sidebarCollapsed
            ? <PanelLeftOpen size={20} />
            : <PanelLeftClose size={20} />}
        </button>

        <button
          className="dc-menu-toggle"
          onClick={onOpenMenu}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <div className="dc-heading-copy">
          <span className="dc-topbar-kicker">DANICLIP STUDIO</span>
          <div className="dc-topbar-title">Creative Workspace</div>
        </div>
      </div>

      <div className="dc-topbar-right">
        <div
          className={`dc-backend-status ${connected ? 'dc-backend-connected' : ''}`}
          title={backendMessage}
        >
          <span className="dc-backend-dot" />

          <div className="dc-backend-copy">
            <strong>
              {connected ? 'Backend Connected' : backendStatus}
            </strong>
            <small>
              {connected ? 'Local engine online' : backendMessage}
            </small>
          </div>

          <MonitorCheck className="dc-backend-icon" size={17} />
        </div>

        <div className="dc-profile">
          <CircleUserRound size={19} />
        </div>
      </div>
    </header>
  )
}
