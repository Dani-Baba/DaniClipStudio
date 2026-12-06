
import { useMemo, useState } from 'react'
import {
  Search, Rocket, Video, Cpu, Captions, Layout,
  HardDrive, ShieldCheck, ChevronDown, ChevronRight,
  PlayCircle, FileVideo, Sparkles, CircleHelp,
  AlertTriangle, CheckCircle2, MessageCircle, BookOpen,
  Zap, FolderOpen, Languages
} from 'lucide-react'
import './HelpSupport.css'

const categories = [
  { id: 'all', label: 'All Topics' },
  { id: 'getting-started', label: 'Getting Started' },
  { id: 'ai', label: 'AI & Transcription' },
  { id: 'layouts', label: 'Layouts & Captions' },
  { id: 'troubleshooting', label: 'Troubleshooting' },
]

const articles = [
  {
    id: 1,
    category: 'getting-started',
    title: 'What is DaniClip Studio?',
    description: 'Learn about the application and its main features.',
    icon: Rocket,
    content: [
      'DaniClip Studio is a local-first video clipping workspace designed to help turn long videos into short-form content.',
      'The application is designed around importing videos, analyzing content, selecting interesting moments, and preparing clips for platforms such as YouTube Shorts, Instagram Reels and TikTok.',
      'The first release focuses on English transcription and offline-first processing.'
    ]
  },
  {
    id: 2,
    category: 'getting-started',
    title: 'How to create a new project',
    description: 'Import a local video or provide a supported video URL.',
    icon: FolderOpen,
    content: [
      'Open the New Project page from the sidebar.',
      'Choose a local video file or enter a supported source URL.',
      'Review the project information and configure your preferred clip settings.',
      'Create the project. Video analysis and processing capabilities will be connected progressively.'
    ]
  },
  {
    id: 3,
    category: 'getting-started',
    title: 'Understanding the workspace',
    description: 'Explore projects, clips, activity and storage.',
    icon: BookOpen,
    content: [
      'Dashboard provides an overview of your workspace.',
      'My Projects is where your video projects are organized.',
      'AI Viral Clips is the planned AI clipping workflow.',
      'Manual Video Editor is the workspace for editing controls.',
      'Clip Library, Activity History and Storage Manager provide dedicated areas for managing your work.'
    ]
  },
  {
    id: 4,
    category: 'ai',
    title: 'Offline and online processing',
    description: 'Understand the available processing modes.',
    icon: Cpu,
    content: [
      'DaniClip Studio is designed with offline processing as its default approach.',
      'Offline processing is intended to use locally installed models after the required downloads are completed.',
      'Online processing is planned as an optional mode for supported external AI services.',
      'Actual processing availability depends on the backend implementation and installed models.'
    ]
  },
  {
    id: 5,
    category: 'ai',
    title: 'Speech transcription',
    description: 'Learn about the initial English transcription system.',
    icon: Languages,
    content: [
      'The initial release is focused on English speech recognition.',
      'DaniClip Studio uses its configured local speech recognition engine for English transcription.',
      'Transcription is intended to preserve the original recognized text separately from editable captions.',
      'Additional language packs, including Urdu support, are planned for future development.'
    ]
  },
  {
    id: 6,
    category: 'layouts',
    title: 'Understanding clip layouts',
    description: 'Explore the planned visual layout presets.',
    icon: Layout,
    content: [
      'Blur Background: a blurred video fills the background while the main video appears in the center.',
      'Streamer + Gameplay: streamer footage appears in one section and gameplay in another.',
      'Split Screen: two video sections share the same output frame.',
      'Full Screen + Captions: the original video fills the frame with captions displayed over it.',
      'AI Auto Detect: the system is intended to recommend a layout based on the available source content.',
      'Layout detection and final video rendering are planned for connection to the generation backend.'
    ]
  },
  {
    id: 7,
    category: 'layouts',
    title: 'Caption customization',
    description: 'Understand caption appearance and editing.',
    icon: Captions,
    content: [
      'Caption preferences include font, size, highlight color and position.',
      'The intended workflow allows users to review and correct recognized words and caption timings.',
      'The original transcript is kept separate from the editable caption layer.',
      'The final caption rendering workflow will be connected to clip generation.'
    ]
  },
  {
    id: 8,
    category: 'troubleshooting',
    title: 'Backend connection problems',
    description: 'What to check if the backend is unavailable.',
    icon: AlertTriangle,
    content: [
      'Check that the backend server is running.',
      'Confirm that the frontend is using the expected API configuration.',
      'Open the backend API documentation at http://127.0.0.1:8000/docs when the backend is running.',
      'Review the backend terminal for error messages before restarting the application.'
    ]
  },
  {
    id: 9,
    category: 'troubleshooting',
    title: 'Video import problems',
    description: 'Basic checks for local files and source URLs.',
    icon: FileVideo,
    content: [
      'Check that the selected video file exists and is accessible.',
      'Verify that the video format is supported by the installed processing tools.',
      'For a URL source, check that the URL is valid and that the source platform is supported.',
      'Some platforms may restrict access or require additional handling.'
    ]
  },
  {
    id: 10,
    category: 'troubleshooting',
    title: 'Build or frontend problems',
    description: 'Basic steps for diagnosing frontend issues.',
    icon: Zap,
    content: [
      'Run npm run build from the frontend directory.',
      'Read the first error shown in the terminal and identify the affected file.',
      'Check that imported components and CSS files exist at the expected paths.',
      'After a successful build, refresh the browser to load the latest interface.'
    ]
  },
]

const categoryNames = {
  'getting-started': 'Getting Started',
  ai: 'AI & Transcription',
  layouts: 'Layouts & Captions',
  troubleshooting: 'Troubleshooting',
}

function HelpSupport() {
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('all')
  const [expandedArticle, setExpandedArticle] = useState(null)

  const filteredArticles = useMemo(() => {
    const query = search.trim().toLowerCase()

    return articles.filter((article) => {
      const matchesCategory =
        activeCategory === 'all' || article.category === activeCategory

      const matchesSearch =
        !query ||
        article.title.toLowerCase().includes(query) ||
        article.description.toLowerCase().includes(query) ||
        article.content.join(' ').toLowerCase().includes(query)

      return matchesCategory && matchesSearch
    })
  }, [search, activeCategory])

  function selectCategory(category) {
    setActiveCategory(category)
    setExpandedArticle(null)
  }

  return (
    <div className="help-page">
      <section className="help-hero">
        <div className="help-hero-content">
          <div className="help-eyebrow">
            <Sparkles size={15} /> HELP CENTER
          </div>

          <h1>How can we help you?</h1>
          <p>
            Find guides, learn about features and troubleshoot
            your DaniClip Studio workspace.
          </p>

          <div className="help-search">
            <Search size={20} />
            <input
              type="search"
              placeholder="Search help articles, features or problems..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            {search && (
              <button onClick={() => setSearch('')} aria-label="Clear search">
                Clear
              </button>
            )}
          </div>

          <div className="help-hero-meta">
            <span><ShieldCheck size={14} /> Local-first application</span>
            <span><BookOpen size={14} /> User guides</span>
          </div>
        </div>

        <div className="help-hero-art">
          <div className="help-art-glow" />
          <div className="help-art-card">
            <div className="help-art-icon"><CircleHelp size={43} /></div>
            <span>WE'RE HERE TO HELP</span>
            <strong>Learn. Create. Improve.</strong>
            <div className="help-art-lines">
              <i /><i /><i />
            </div>
          </div>
          <div className="help-art-float help-float-one"><Video size={19} /></div>
          <div className="help-art-float help-float-two"><Captions size={19} /></div>
        </div>
      </section>

      <section className="help-category-section">
        <div className="help-section-heading">
          <div>
            <span className="help-section-kicker">EXPLORE KNOWLEDGE BASE</span>
            <h2>Browse help topics</h2>
          </div>
          <span className="help-result-count">{articles.length} articles</span>
        </div>

        <div className="help-category-list">
          {categories.map((category) => (
            <button
              key={category.id}
              className={`help-category-btn ${activeCategory === category.id ? 'active' : ''}`}
              onClick={() => selectCategory(category.id)}
            >
              {category.label}
            </button>
          ))}
        </div>
      </section>

      <section className="help-articles-section">
        <div className="help-section-heading">
          <div>
            <span className="help-section-kicker">HELP ARTICLES</span>
            <h2>
              {search ? 'Search results' :
                activeCategory === 'all' ? 'Popular help topics' :
                  categoryNames[activeCategory]}
            </h2>
          </div>
          <span className="help-result-count">
            {filteredArticles.length} results
          </span>
        </div>

        {filteredArticles.length > 0 ? (
          <div className="help-article-list">
            {filteredArticles.map((article) => {
              const Icon = article.icon
              const expanded = expandedArticle === article.id

              return (
                <div
                  className={`help-article-card ${expanded ? 'expanded' : ''}`}
                  key={article.id}
                >
                  <button
                    className="help-article-trigger"
                    onClick={() => setExpandedArticle(expanded ? null : article.id)}
                    aria-expanded={expanded}
                  >
                    <div className="help-article-icon"><Icon size={20} /></div>

                    <div className="help-article-info">
                      <span>{categoryNames[article.category]}</span>
                      <h3>{article.title}</h3>
                      <p>{article.description}</p>
                    </div>

                    <div className="help-article-arrow">
                      {expanded ? <ChevronDown size={19} /> : <ChevronRight size={19} />}
                    </div>
                  </button>

                  {expanded && (
                    <div className="help-article-body">
                      {article.content.map((paragraph, index) => (
                        <div className="help-article-paragraph" key={index}>
                          <span>{index + 1}</span>
                          <p>{paragraph}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        ) : (
          <div className="help-no-results">
            <div><Search size={28} /></div>
            <h3>No articles found</h3>
            <p>Try another search term or choose a different category.</p>
            <button onClick={() => {
              setSearch('')
              setActiveCategory('all')
            }}>
              Clear filters
            </button>
          </div>
        )}
      </section>

      <section className="help-quick-tips">
        <div className="help-tip-icon"><PlayCircle size={23} /></div>
        <div>
          <span>QUICK START</span>
          <h3>New to DaniClip Studio?</h3>
          <p>Start with the Getting Started articles to understand your workspace and project workflow.</p>
        </div>
        <button onClick={() => selectCategory('getting-started')}>
          Explore guides <ChevronRight size={16} />
        </button>
      </section>

      <section className="help-support-footer">
        <div className="help-support-icon"><MessageCircle size={22} /></div>
        <div>
          <h3>Need more help?</h3>
          <p>
            DaniClip Studio is under active development. Some features and
            workflows are still being implemented.
          </p>
        </div>
        <div className="help-support-status">
          <span />
          Development in progress
        </div>
      </section>
    </div>
  )
}

export default HelpSupport

