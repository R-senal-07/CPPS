import { useEffect, useState } from 'react'
import { api } from '../services/api'

type Student = {
  name: string
  email: string
  placement_percentage: number
  missing_skills: string[]
  created_at: string
  updated_at: string
}

type Stats = {
  avg_placement_rate: number
  total_students: number
  common_missing_skills: string[]
}

export default function AdminDashboard() {
  const [students, setStudents] = useState<Student[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editing, setEditing] = useState<Record<string, { placement: string; skills: string }>>({})

  const load = async () => {
    setError(null)
    setLoading(true)
    try {
      const [s, st] = await Promise.all([
        api.get('/students'),
        api.get('/admin/stats')
      ])
      setStudents(s.data)
      setStats(st.data)
    } catch (e: any) {
      setError(e?.message ?? 'Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const startEdit = (s: Student) => {
    setEditing((prev) => ({
      ...prev,
      [s.email]: {
        placement: String(s.placement_percentage),
        skills: s.missing_skills.join(', ')
      }
    }))
  }

  const cancelEdit = (email: string) => {
    setEditing((prev) => {
      const { [email]: _, ...rest } = prev
      return rest
    })
  }

  const saveEdit = async (s: Student) => {
    const form = editing[s.email]
    if (!form) return
    const placement = parseFloat(form.placement)
    if (Number.isNaN(placement) || placement < 0 || placement > 100) {
      alert('Placement must be a number between 0 and 100')
      return
    }
    const skills = form.skills.split(',').map(v => v.trim()).filter(Boolean)
    try {
      await api.put(`/student/${encodeURIComponent(s.email)}`, {
        name: s.name,
        email: s.email,
        placement_percentage: placement,
        missing_skills: skills
      })
      await load()
      cancelEdit(s.email)
    } catch (e: any) {
      alert(e?.response?.data?.detail ?? 'Failed to save')
    }
  }

  const handleDelete = async (email: string) => {
    if (!confirm(`Delete ${email}?`)) return
    try {
      await api.delete(`/student/${encodeURIComponent(email)}`)
      await load()
    } catch (e: any) {
      alert(e?.response?.data?.detail ?? 'Failed to delete')
    }
  }

  return (
    <div>
      <h3>Admin Dashboard</h3>
      {loading && <div>Loading...</div>}
      {error && <div style={{ color: 'crimson' }}>{error}</div>}
      {stats && (
        <div style={{ margin: '12px 0', padding: 12, border: '1px solid #ddd', borderRadius: 8 }}>
          <div><strong>Total Students:</strong> {stats.total_students}</div>
          <div><strong>Average Placement Rate:</strong> {stats.avg_placement_rate.toFixed(2)}%</div>
          <div><strong>Common Missing Skills:</strong> {stats.common_missing_skills.join(', ') || '—'}</div>
        </div>
      )}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              <th style={{ textAlign: 'left', borderBottom: '1px solid #eee', padding: 8 }}>Name</th>
              <th style={{ textAlign: 'left', borderBottom: '1px solid #eee', padding: 8 }}>Email</th>
              <th style={{ textAlign: 'left', borderBottom: '1px solid #eee', padding: 8 }}>Placement %</th>
              <th style={{ textAlign: 'left', borderBottom: '1px solid #eee', padding: 8 }}>Missing Skills</th>
              <th style={{ textAlign: 'left', borderBottom: '1px solid #eee', padding: 8 }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {students.map((s) => (
              <tr key={s.email}>
                <td style={{ borderBottom: '1px solid #f5f5f5', padding: 8 }}>{s.name}</td>
                <td style={{ borderBottom: '1px solid #f5f5f5', padding: 8 }}>{s.email}</td>
                <td style={{ borderBottom: '1px solid #f5f5f5', padding: 8 }}>
                  {editing[s.email] ? (
                    <input
                      value={editing[s.email].placement}
                      onChange={(e) => setEditing(prev => ({ ...prev, [s.email]: { ...prev[s.email], placement: e.target.value } }))}
                      style={{ width: 100 }}
                    />
                  ) : (
                    `${s.placement_percentage.toFixed(2)}%`
                  )}
                </td>
                <td style={{ borderBottom: '1px solid #f5f5f5', padding: 8 }}>
                  {editing[s.email] ? (
                    <input
                      value={editing[s.email].skills}
                      onChange={(e) => setEditing(prev => ({ ...prev, [s.email]: { ...prev[s.email], skills: e.target.value } }))}
                      style={{ width: '100%' }}
                    />
                  ) : (
                    s.missing_skills.join(', ')
                  )}
                </td>
                <td style={{ borderBottom: '1px solid #f5f5f5', padding: 8 }}>
                  {editing[s.email] ? (
                    <>
                      <button onClick={() => saveEdit(s)} style={{ marginRight: 8 }}>Save</button>
                      <button onClick={() => cancelEdit(s.email)} style={{ marginRight: 8 }}>Cancel</button>
                    </>
                  ) : (
                    <button onClick={() => startEdit(s)} style={{ marginRight: 8 }}>Edit</button>
                  )}
                  <button onClick={() => handleDelete(s.email)} style={{ color: 'crimson' }}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}


