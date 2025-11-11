import { signInWithPopup, GoogleAuthProvider, signInWithEmailAndPassword, createUserWithEmailAndPassword } from 'firebase/auth'
import { FormEvent, useState } from 'react'
import { auth } from '../services/firebase'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)

  const handleGoogle = async () => {
    setError(null)
    try {
      const provider = new GoogleAuthProvider()
      await signInWithPopup(auth, provider)
    } catch (e: any) {
      setError(e?.message ?? 'Google sign-in failed')
    }
  }

  const handleEmail = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await signInWithEmailAndPassword(auth, email, password)
    } catch {
      try {
        await createUserWithEmailAndPassword(auth, email, password)
      } catch (e: any) {
        setError(e?.message ?? 'Email sign-in failed')
      }
    }
  }

  return (
    <div style={{ maxWidth: 420, margin: '100px auto', padding: 24, border: '1px solid #ddd', borderRadius: 8 }}>
      <h3 style={{ marginBottom: 16 }}>Login to CPPS</h3>
      <button onClick={handleGoogle} style={{ width: '100%', padding: 10, marginBottom: 12 }}>Continue with Google</button>
      <div style={{ textAlign: 'center', margin: '8px 0' }}>or</div>
      <form onSubmit={handleEmail}>
        <input placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} style={{ width: '100%', padding: 10, marginBottom: 8 }} />
        <input placeholder="Password" type="password" value={password} onChange={e => setPassword(e.target.value)} style={{ width: '100%', padding: 10, marginBottom: 8 }} />
        <button type="submit" style={{ width: '100%', padding: 10 }}>Continue</button>
      </form>
      {error && <div style={{ marginTop: 12, color: 'crimson' }}>{error}</div>}
    </div>
  )
}


