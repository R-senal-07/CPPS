import { useEffect, useState } from 'react'
import { onAuthStateChanged, signOut, User } from 'firebase/auth'
import { auth } from './services/firebase'
import Login from './components/Login'
import StudentDashboard from './pages/StudentDashboard'
import AdminDashboard from './pages/AdminDashboard'

function App() {
  const [user, setUser] = useState<User | null>(null)
  const [isAdmin, setIsAdmin] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const unsub = onAuthStateChanged(auth, async (u) => {
      setUser(u)
      // Simple admin check: emails listed in env ADMIN_EMAILS (comma-separated)
      const admins = (import.meta.env.VITE_ADMIN_EMAILS ?? '').split(',').map((e: string) => e.trim().toLowerCase()).filter(Boolean)
      setIsAdmin(u?.email ? admins.includes(u.email.toLowerCase()) : false)
      setLoading(false)
    })
    return () => unsub()
  }, [])

  if (loading) return <div style={{ padding: 24 }}>Loading...</div>

  if (!user) return <Login />

  return (
    <div style={{ maxWidth: 1000, margin: '0 auto', padding: 24 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>College Placement Prediction System</h2>
        <div>
          <span style={{ marginRight: 12 }}>{user.displayName ?? user.email}</span>
          <button onClick={() => signOut(auth)}>Logout</button>
        </div>
      </div>
      {isAdmin ? <AdminDashboard /> : <StudentDashboard user={user} />}
    </div>
  )
}

export default App


