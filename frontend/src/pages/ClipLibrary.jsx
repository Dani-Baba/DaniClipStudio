
import { useState } from 'react'
import { Link } from 'react-router'
import {
  Search, Film, Grid2X2, List, SlidersHorizontal,
  Play, Clock3, MoreHorizontal, Download, Pencil,
  Trash2, Plus, Sparkles, FolderOpen, Video,
  LayoutGrid, ArrowUpDown
} from 'lucide-react'
import './ClipLibrary.css'

function ClipLibrary() {
  const [view, setView] = useState('grid')
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [sort, setSort] = useState('newest')

  const clips = []

  const filteredClips = clips.filter((clip) => {
    const matchesSearch = clip.name.toLowerCase().includes(search.toLowerCase())
    const matchesFilter = filter === 'all' || clip.type === filter
    return matchesSearch && matchesFilter
  })

  return (
    <main className="clip-library-page">
      <section className="clip-library-heading">
        <div>
          <span className="clip-library-eyebrow">YOUR CREATIVE ASSETS</span>
          <h1>Clip Library</h1>
          <p>All your video clips, organized in one creative workspace.</p>
        </div>
        <Link to="/new-project" className="clip-library-create-button">
          <Plus size={17} />
          Create New Project
        </Link>
      </section>

      <section className="clip-library-overview">
        <div className="clip-library-stat-card">
          <div className="clip-library-stat-icon purple"><Film size={20} /></div>
          <div>
            <span>Total Clips</span>
            <strong>0</strong>
            <small>Your complete clip collection</small>
          </div>
        </div>
        <div className="clip-library-stat-card">
          <div className="clip-library-stat-icon blue"><Video size={20} /></div>
          <div>
            <span>AI Generated</span>
            <strong>0</strong>
            <small>Created with AI workflows</small>
          </div>
        </div>
        <div className="clip-library-stat-card">
          <div className="clip-library-stat-icon green"><Clock3 size={20} /></div>
          <div>
            <span>Total Duration</span>
            <strong>00:00</strong>
            <small>Combined clip length</small>
          </div>
        </div>
        <div className="clip-library-stat-card">
          <div className="clip-library-stat-icon orange"><FolderOpen size={20} /></div>
          <div>
            <span>Projects</span>
            <strong>0</strong>
            <small>Projects with saved clips</small>
          </div>
        </div>
      </section>

      <section className="clip-library-content">
        <div className="clip-library-content-heading">
          <div>
            <span className="clip-library-section-label">MEDIA COLLECTION</span>
            <h2>Your Clips <span>({filteredClips.length})</span></h2>
          </div>
          <div className="clip-library-view-toggle">
            <button
              className={view === 'grid' ? 'active' : ''}
              onClick={() => setView('grid')}
              title="Grid view"
            >
              <Grid2X2 size={17} />
            </button>
            <button
              className={view === 'list' ? 'active' : ''}
              onClick={() => setView('list')}
              title="List view"
            >
              <List size={18} />
            </button>
          </div>
        </div>

        <div className="clip-library-toolbar">
          <div className="clip-library-search">
            <Search size={17} />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search your clips..."
              aria-label="Search clips"
            />
          </div>

          <div className="clip-library-filters">
            <div className="clip-library-filter-control">
              <SlidersHorizontal size={15} />
              <select
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
                aria-label="Filter clips"
              >
                <option value="all">All Clips</option>
                <option value="ai">AI Generated</option>
                <option value="manual">Manual Edits</option>
              </select>
            </div>
            <div className="clip-library-filter-control">
              <ArrowUpDown size={15} />
              <select
                value={sort}
                onChange={(event) => setSort(event.target.value)}
                aria-label="Sort clips"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="name">Name</option>
              </select>
            </div>
          </div>
        </div>

        {filteredClips.length === 0 ? (
          <div className="clip-library-empty">
            <div className="clip-library-empty-art">
              <div className="clip-library-empty-glow" />
              <div className="clip-library-empty-icon">
                <Film size={34} />
              </div>
              <div className="clip-library-floating-icon one"><Play size={14} /></div>
              <div className="clip-library-floating-icon two"><Sparkles size={15} /></div>
              <div className="clip-library-floating-icon three"><LayoutGrid size={14} /></div>
            </div>

            <span className="clip-library-empty-kicker">YOUR NEXT MASTERPIECE STARTS HERE</span>
            <h3>No clips in your library yet</h3>
            <p>
              Once you generate or save clips from your projects,
              they will appear here. Your creative collection starts with your first clip.
            </p>
            <Link to="/new-project" className="clip-library-empty-button">
              <Plus size={17} />
              Start Your First Project
            </Link>
            <div className="clip-library-empty-footer">
              <Sparkles size={14} />
              Your clips stay stored locally on your device
            </div>
          </div>
        ) : (
          <div className={`clip-library-results ${view}`}>
            {filteredClips.map((clip) => (
              <article className="clip-library-item" key={clip.id}>
                <div className="clip-library-thumbnail">
                  <button className="clip-library-play" title="Preview clip">
                    <Play size={19} fill="currentColor" />
                  </button>
                </div>
                <div className="clip-library-item-info">
                  <strong>{clip.name}</strong>
                  <span>{clip.duration}</span>
                </div>
                <button className="clip-library-more" title="Clip actions">
                  <MoreHorizontal size={19} />
                </button>
              </article>
            ))}
          </div>
        )}
      </section>

      <div className="clip-library-note">
        <Sparkles size={16} />
        <span>Clip Library is ready for your future generated and edited video assets.</span>
      </div>
    </main>
  )
}

export default ClipLibrary
