
import {
  LayoutDashboard,
  Plus,
  Sparkles,
  Scissors,
  FolderKanban,
  Library,
  Activity,
  HardDrive,
  Settings,
  CircleHelp,
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', path: '/', icon: LayoutDashboard, section: 'WORKSPACE' },
  { name: 'New Project', path: '/new-project', icon: Plus, section: 'WORKSPACE' },
  { name: 'AI Viral Clips', path: '/ai-viral-clips', icon: Sparkles, section: 'WORKSPACE' },
  { name: 'Manual Video Editor', path: '/editor', icon: Scissors, section: 'WORKSPACE' },
  { name: 'My Projects', path: '/projects', icon: FolderKanban, section: 'LIBRARY' },
  { name: 'Clip Library', path: '/clip-library', icon: Library, section: 'LIBRARY' },
  { name: 'Activity History', path: '/activity', icon: Activity, section: 'LIBRARY' },
  { name: 'Storage Manager', path: '/storage', icon: HardDrive, section: 'LIBRARY' },
  { name: 'Settings', path: '/settings', icon: Settings, section: 'PREFERENCES' },
  { name: 'Help & Support', path: '/help', icon: CircleHelp, section: 'PREFERENCES' },
]

export default navigation
