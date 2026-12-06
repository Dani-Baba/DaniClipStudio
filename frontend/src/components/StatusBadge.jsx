
export default function StatusBadge({ status }) {
  const value = status?.toLowerCase() || 'unknown'

  return (
    <span className={`status-badge status-${value}`}>
      {status || 'Unknown'}
    </span>
  )
}
