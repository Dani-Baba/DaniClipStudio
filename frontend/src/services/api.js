
const API_BASE_URL = '/api'

async function apiRequest(endpoint, options = {}) {
  const isFormData =
    typeof FormData !== 'undefined' && options.body instanceof FormData

  const config = {
    ...options,
    headers: {
      ...(options.body && !isFormData
        ? { 'Content-Type': 'application/json' }
        : {}),
      ...options.headers,
    },
  }

  let response

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, config)
  } catch {
    throw new Error('Unable to connect to DaniClip Studio backend.')
  }

  if (response.status === 204) {
    return null
  }

  let data

  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : detail?.message ||
          data?.message ||
          `Request failed with status ${response.status}`

    throw new Error(message)
  }

  return data
}

// Backend Health
export function getBackendStatus() {
  return apiRequest('/')
}

// Projects
export function getProjects() {
  return apiRequest('/projects/')
}

export function getProject(projectId) {
  return apiRequest(`/projects/${projectId}`)
}

export function createProject(projectData) {
  return apiRequest('/projects/', {
    method: 'POST',
    body: JSON.stringify(projectData),
  })
}

export function updateProject(projectId, projectData) {
  return apiRequest(`/projects/${projectId}`, {
    method: 'PATCH',
    body: JSON.stringify(projectData),
  })
}

export function deleteProject(projectId) {
  return apiRequest(`/projects/${projectId}`, {
    method: 'DELETE',
  })
}

// Project Source Video
export function getProjectSourceVideoUrl(projectId) {
  return `${API_BASE_URL}/projects/${projectId}/source-video`
}

// Persistent Project Thumbnail
export function getProjectThumbnailUrl(projectId) {
  return `${API_BASE_URL}/projects/${projectId}/thumbnail`
}

// Source URL Metadata
export function getSourceMetadata(sourceUrl) {
  return apiRequest('/source-intake/metadata', {
    method: 'POST',
    body: JSON.stringify({
      source_url: sourceUrl,
    }),
  })
}

// Create Project and Automatically Queue Source Download
export function createProjectFromUrl(
  sourceUrl,
  downloadQuality = '1080p'
) {
  return apiRequest('/source-intake/project', {
    method: 'POST',
    body: JSON.stringify({
      source_url: sourceUrl,
      download_quality: downloadQuality,
    }),
  })
}

// Upload Local Video
export function uploadLocalVideo({
  projectName,
  description = '',
  videoFile,
}) {
  const formData = new FormData()

  formData.append('project_name', projectName)
  formData.append('description', description)
  formData.append('video', videoFile)

  return apiRequest('/local-upload/projects/', {
    method: 'POST',
    body: formData,
  })
}

// Project Generation Settings
export function saveProjectGenerationSettings(projectId, settings) {
  return apiRequest(`/projects/${projectId}/settings/`, {
    method: 'PUT',
    body: JSON.stringify(settings),
  })
}

export function getProjectGenerationSettings(projectId) {
  return apiRequest(`/projects/${projectId}/settings/`)
}

// Processing Jobs
export function getProcessingJobs(projectId) {
  const query =
    projectId == null
      ? ''
      : `?project_id=${encodeURIComponent(projectId)}`

  return apiRequest(`/processing-jobs/${query}`)
}

export function getProcessingJob(jobId) {
  return apiRequest(`/processing-jobs/${jobId}`)
}

export function createProcessingJob(jobData) {
  return apiRequest('/processing-jobs/', {
    method: 'POST',
    body: JSON.stringify(jobData),
  })
}

export function updateProcessingJob(jobId, jobData) {
  return apiRequest(`/processing-jobs/${jobId}`, {
    method: 'PATCH',
    body: JSON.stringify(jobData),
  })
}

export function cancelProcessingJob(jobId) {
  return apiRequest(`/processing-jobs/${jobId}/cancel`, {
    method: 'POST',
  })
}

// Start Transcription + Automatic Visual Analysis + Fusion
export function startProjectTranscription(projectId) {
  return apiRequest(
    `/processing-jobs/projects/${projectId}/transcription`,
    {
      method: 'POST',
    }
  )
}

// Generate Clips
export function generateProjectClips(projectId) {
  return apiRequest(`/processing-jobs/projects/${projectId}/generate`, {
    method: 'POST',
  })
}

// Original Transcripts (Read Only)
export function getProjectTranscripts(projectId) {
  return apiRequest(`/captions/projects/${projectId}/transcripts`)
}

export function getOriginalTranscript(transcriptId) {
  return apiRequest(`/captions/transcripts/${transcriptId}`)
}

// Generated Clips
export function getGeneratedClips(projectId) {
  const query = projectId
    ? `?project_id=${encodeURIComponent(projectId)}`
    : ''

  return apiRequest(`/generated-clips/${query}`)
}

export function getGeneratedClip(clipId) {
  return apiRequest(`/generated-clips/${clipId}`)
}

export function getGeneratedClipVideoUrl(clipId) {
  return `${API_BASE_URL}/generated-clips/${clipId}/video`
}

export function createGeneratedClip(clipData) {
  return apiRequest('/generated-clips/', {
    method: 'POST',
    body: JSON.stringify(clipData),
  })
}

export function updateGeneratedClip(clipId, clipData) {
  return apiRequest(`/generated-clips/${clipId}`, {
    method: 'PATCH',
    body: JSON.stringify(clipData),
  })
}

export function deleteGeneratedClip(clipId) {
  return apiRequest(`/generated-clips/${clipId}`, {
    method: 'DELETE',
  })
}

// Individual Clip Re-render
export function rerenderGeneratedClip(projectId, clipId, settings) {
  return apiRequest(
    `/processing-jobs/projects/${projectId}/clips/${clipId}/rerender`,
    {
      method: 'POST',
      body: JSON.stringify(settings),
    }
  )
}

// Application Settings
export function getAppSettings() {
  return apiRequest('/app-settings/')
}

export function getAppSetting(settingKey) {
  return apiRequest(
    `/app-settings/${encodeURIComponent(settingKey)}`
  )
}

export function saveAppSetting(settingKey, settingValue) {
  return apiRequest(
    `/app-settings/${encodeURIComponent(settingKey)}`,
    {
      method: 'PUT',
      body: JSON.stringify({
        setting_value: settingValue,
      }),
    }
  )
}

export function deleteAppSetting(settingKey) {
  return apiRequest(
    `/app-settings/${encodeURIComponent(settingKey)}`,
    {
      method: 'DELETE',
    }
  )
}
