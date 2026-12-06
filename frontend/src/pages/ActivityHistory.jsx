
import { useMemo, useState } from 'react'
import {
  Activity,
  Search,
  Filter,
  CheckCircle2,
  Clock3,
  AlertCircle,
  FolderPlus,
  Video,
  Scissors,
  Settings2,
  RefreshCw,
  CalendarDays,
  ArrowUpRight,
  ListFilter,
  Sparkles,
} from 'lucide-react'
import './ActivityHistory.css'

const activities = []

const activityTypes = [
  'All Activity',
  'Projects',
  'Video Processing',
  'Clips',
  'Settings',
]

function ActivityHistory() {
  const [search, setSearch] = useState('')
  const [activeFilter, setActiveFilter] = useState('All Activity')
  const [dateFilter, setDateFilter] = useState('all')

  const filteredActivities = useMemo(() => {
    return activities.filter((item) => {
      const matchesSearch =
        item.title.toLowerCase().includes(search.toLowerCase()) ||
        item.description.toLowerCase().includes(search.toLowerCase())

      const matchesType =
        activeFilter === 'All Activity' ||
        item.category === activeFilter

      return matchesSearch && matchesType
    })
  }, [search, activeFilter])

  const stats = [
    {
      label: 'Total Activities',
      value: '0',
      note: 'All recorded events',
      icon: Activity,
      color: 'purple',
    },
    {
      label: 'Completed',
      value: '0',
      note: 'Successfully finished',
      icon: CheckCircle2,
      color: 'green',
    },
    {
      label: 'In Progress',
      value: '0',
      note: 'Currently running',
      icon: Clock3,
      color: 'blue',
    },
    {
      label: 'Failed',
      value: '0',
      note: 'Needs attention',
      icon: AlertCircle,
      color: 'red',
    },
  ]

  function getActivityIcon(type) {
    const icons = {
      Projects: FolderPlus,
      'Video Processing': Video,
      Clips: Scissors,
      Settings: Settings2,
    }

    return icons[type] || Activity
  }

  function getStatusIcon(status) {
    if (status === 'Completed') return CheckCircle2
    if (status === 'Failed') return AlertCircle
    return Clock3
  }

  return (
    <main className="activity-page">
      <section className="activity-hero">
        <div className="activity-hero-content">
          <div className="activity-eyebrow">
            <span className="activity-eyebrow-dot" />
            WORKSPACE MONITOR
          </div>

          <h1>Activity History</h1>

          <p>
            Keep track of everything happening inside your
            DaniClip Studio workspace.
          </p>
        </div>

        <div className="activity-hero-icon">
          <Activity size={35} strokeWidth={1.6} />
          <span className="activity-orbit activity-orbit-one" />
          <span className="activity-orbit activity-orbit-two" />
        </div>
      </section>

      <section className="activity-stats">
        {stats.map((stat) => {
          const Icon = stat.icon

          return (
            <article
              className={`activity-stat-card ${stat.color}`}
              key={stat.label}
            >
              <div className="activity-stat-top">
                <div className="activity-stat-icon">
                  <Icon size={20} />
                </div>
                <span className="activity-stat-indicator" />
              </div>

              <div className="activity-stat-value">
                {stat.value}
              </div>

              <h3>{stat.label}</h3>
              <p>{stat.note}</p>
            </article>
          )
        })}
      </section>

      <section className="activity-toolbar">
        <div className="activity-toolbar-heading">
          <div>
            <h2>Recent Activities</h2>
            <p>Review your latest workspace events</p>
          </div>

          <span className="activity-count">
            {filteredActivities.length} events
          </span>
        </div>

        <div className="activity-controls">
          <div className="activity-search">
            <Search size={18} />
            <input
              type="text"
              placeholder="Search activities..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <div className="activity-date-filter">
            <CalendarDays size={17} />
            <select
              value={dateFilter}
              onChange={(event) => setDateFilter(event.target.value)}
            >
              <option value="all">All time</option>
              <option value="today">Today</option>
              <option value="week">Last 7 days</option>
              <option value="month">Last 30 days</option>
            </select>
          </div>
        </div>
      </section>

      <section className="activity-filter-row">
        <div className="activity-filter-label">
          <ListFilter size={16} />
          <span>FILTER BY</span>
        </div>

        <div className="activity-filter-buttons">
          {activityTypes.map((type) => (
            <button
              key={type}
              type="button"
              className={
                activeFilter === type ? 'active' : ''
              }
              onClick={() => setActiveFilter(type)}
            >
              {type}
            </button>
          ))}
        </div>
      </section>

      <section className="activity-feed-panel">
        <div className="activity-feed-header">
          <div>
            <h2>Activity Timeline</h2>
            <p>Your workspace activity will appear here</p>
          </div>

          <button
            type="button"
            className="activity-refresh-button"
            onClick={() => {
              setSearch('')
              setActiveFilter('All Activity')
              setDateFilter('all')
            }}
            title="Reset filters"
          >
            <RefreshCw size={16} />
            Reset filters
          </button>
        </div>

        {filteredActivities.length === 0 ? (
          <div className="activity-empty-state">
            <div className="activity-empty-visual">
              <div className="activity-empty-ring" />
              <div className="activity-empty-icon">
                <Activity size={35} />
              </div>
              <span className="activity-empty-spark spark-one">
                <Sparkles size={16} />
              </span>
              <span className="activity-empty-spark spark-two">
                <Clock3 size={17} />
              </span>
            </div>

            <h3>
              {search
                ? 'No matching activities'
                : 'Your timeline is waiting'}
            </h3>

            <p>
              {search
                ? 'Try another search term or reset your filters.'
                : 'Once you create projects and process videos, your workspace activity will appear here.'}
            </p>

            <a
              href="/new-project"
              className="activity-create-link"
            >
              Create your first project
              <ArrowUpRight size={17} />
            </a>
          </div>
        ) : (
          <div className="activity-timeline">
            {filteredActivities.map((item) => {
              const Icon = getActivityIcon(item.category)
              const StatusIcon = getStatusIcon(item.status)

              return (
                <article
                  className="activity-item"
                  key={item.id}
                >
                  <div className="activity-item-icon">
                    <Icon size={19} />
                  </div>

                  <div className="activity-item-content">
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>
                    <span>{item.time}</span>
                  </div>

                  <div
                    className={`activity-item-status ${item.status.toLowerCase()}`}
                  >
                    <StatusIcon size={14} />
                    {item.status}
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <footer className="activity-footer-note">
        <div className="activity-footer-icon">
          <Filter size={16} />
        </div>
        <p>
          Activity history is stored locally in your DaniClip
          Studio workspace. Your data stays on your device.
        </p>
      </footer>
    </main>
  )
}

export default ActivityHistory
