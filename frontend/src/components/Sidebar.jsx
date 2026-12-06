
import { NavLink } from 'react-router'
import { X, Video, Plus } from 'lucide-react'
import navigation from '../navigation'
import './Navigation.css'

const sections = ['WORKSPACE', 'LIBRARY', 'PREFERENCES']

export default function Sidebar({ mobileMenuOpen, closeMobileMenu }) {
  return (
    <>
      {mobileMenuOpen && (
        <button
          className="dc-overlay"
          aria-label="Close navigation"
          onClick={closeMobileMenu}
        />
      )}

      <aside className={`dc-sidebar ${mobileMenuOpen ? 'dc-sidebar-open' : ''}`}>
        <div className="dc-brand">
          <div className="dc-brand-mark">
            <Video size={21} strokeWidth={2.2} />
          </div>

          <div className="dc-brand-copy">
            <div className="dc-brand-name">
              DaniClip <span>Studio</span>
            </div>
            <div className="dc-brand-caption">AI VIDEO WORKSPACE</div>
          </div>

          <button
            className="dc-mobile-close"
            onClick={closeMobileMenu}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        <div className="dc-sidebar-scroll">
          {sections.map((section) => (
            <div className="dc-nav-section" key={section}>
              <div className="dc-section-label">{section}</div>

              <nav className="dc-navigation">
                {navigation
                  .filter((item) => item.section === section)
                  .map((item) => {
                    const Icon = item.icon

                    return (
                      <NavLink
                        key={item.path}
                        to={item.path}
                        end={item.path === '/'}
                        onClick={closeMobileMenu}
                        className={({ isActive }) =>
                          `dc-nav-item ${isActive ? 'dc-nav-active' : ''}`
                        }
                      >
                        <span className="dc-nav-icon">
                          <Icon size={18} strokeWidth={1.9} />
                        </span>

                        <span className="dc-nav-name">{item.name}</span>

                        {item.path === '/new-project' && (
                          <span className="dc-nav-plus">
                            <Plus size={14} />
                          </span>
                        )}
                      </NavLink>
                    )
                  })}
              </nav>
            </div>
          ))}
        </div>

        <div className="dc-sidebar-bottom">
          <div className="dc-local-card">
            <span className="dc-local-indicator" />

            <div className="dc-local-copy">
              <strong>Local Workspace</strong>
              <span>Private - On this device</span>
            </div>

            <span className="dc-local-status">LOCAL</span>
          </div>

          <div className="dc-creator">
            <span className="dc-creator-label">CREATED BY</span>
            <strong>Danish AI Automation &amp; Software Engineer</strong>
          </div>
        </div>
      </aside>
    </>
  )
}
