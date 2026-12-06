
import { useEffect, useState } from 'react'
import { getProjects } from '../services/api'

export default function useProjects() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function refreshProjects() {
    setLoading(true)

    try {
      const data = await getProjects()
      setProjects(Array.isArray(data) ? data : [])
      setError('')
    } catch (err) {
      setError(err.message || 'Could not load projects.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true

    getProjects()
      .then((data) => {
        if (!active) return

        setProjects(Array.isArray(data) ? data : [])
        setError('')
      })
      .catch((err) => {
        if (!active) return

        setError(err.message || 'Could not load projects.')
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })

    return () => {
      active = false
    }
  }, [])

  return {
    projects,
    loading,
    error,
    refreshProjects,
  }
}
