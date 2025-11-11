import { useState } from 'react'
import type { User } from 'firebase/auth'
import { api } from '../services/api'

export default function StudentDashboard({ user }: { user: User }) {
  const [resume, setResume] = useState<File | null>(null)
  const [jdFile, setJdFile] = useState<File | null>(null)
  const [jdText, setJdText] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<null | {
    name: string
    email: string
    placement_percentage: number
    missing_skills: string[]
  }>(null)
  const [error, setError] = useState<string | null>(null)

  const handlePredict = async () => {
    if (!resume) {
      setError('Please upload your resume.')
      return
    }
    if (!jdFile && !jdText.trim()) {
      setError('Please upload or paste a job description.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const form = new FormData()
      form.append('name', user.displayName ?? user.email ?? '')
      form.append('email', user.email ?? '')
      form.append('resume_file', resume)
      if (jdFile) {
        form.append('jd_file', jdFile)
      } else {
        form.append('jd_text', jdText)
      }
      const { data } = await api.post('/predict', form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      setResult(data)
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? 'Prediction failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h3>Student Dashboard</h3>
      <div style={{ display: 'grid', gap: 12, maxWidth: 700 }}>
        <div>
          <label>Upload Resume (PDF/DOCX)</label>
          <input type="file" accept=".pdf,.docx,.doc" onChange={e => setResume(e.target.files?.[0] ?? null)} />
        </div>
        <div>
          <label>Upload JD (optional)</label>
          <input type="file" accept=".pdf,.docx,.doc,.txt" onChange={e => setJdFile(e.target.files?.[0] ?? null)} />
        </div>
        <div>
          <label>Or paste JD</label>
          <textarea rows={6} placeholder="Paste job description..." style={{ width: '100%' }} value={jdText} onChange={e => setJdText(e.target.value)} />
        </div>
        <div>
          <button onClick={handlePredict} disabled={loading}>{loading ? 'Predicting...' : 'Predict'}</button>
        </div>
        {error && <div style={{ color: 'crimson' }}>{error}</div>}
        {result && (
          <div style={{ marginTop: 16, padding: 12, border: '1px solid #ddd', borderRadius: 8 }}>
            <div><strong>Name:</strong> {result.name}</div>
            <div><strong>Email:</strong> {result.email}</div>
            <div><strong>Placement %:</strong> {result.placement_percentage.toFixed(2)}%</div>
            <div><strong>Missing Skills:</strong> {result.missing_skills.length ? result.missing_skills.join(', ') : 'None'}</div>
          </div>
        )}
      </div>
    </div>
  )
}


