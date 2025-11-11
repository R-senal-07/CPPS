import axios from 'axios'
import { auth } from './firebase'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 60000
})

api.interceptors.request.use(async (config) => {
  const user = auth.currentUser
  if (user) {
    try {
      const token = await user.getIdToken()
      config.headers = {
        ...(config.headers || {}),
        Authorization: `Bearer ${token}`
      }
    } catch {
      // ignore token errors; request proceeds unauthenticated
    }
  }
  return config
})


