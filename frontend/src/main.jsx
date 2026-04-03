import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { GoogleOAuthProvider } from '@react-oauth/google'
import './index.css'
import App from './App.jsx'

const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID

console.log('Environment check:', {
  clientId: clientId ? `${clientId.substring(0, 20)}...` : 'NOT FOUND',
  allEnv: Object.keys(import.meta.env).filter(key => key.startsWith('VITE_'))
})

if (!clientId) {
  console.error('❌ VITE_GOOGLE_CLIENT_ID is not configured. Google Sign-In will not work.')
  console.error('Please ensure:')
  console.error('1. You have a .env file in the frontend directory')
  console.error('2. The .env file contains: VITE_GOOGLE_CLIENT_ID=your-client-id')
  console.error('3. You have restarted the Vite dev server after creating/updating .env')
}

if (!clientId) {
  console.error('Cannot proceed without clientId. Please configure VITE_GOOGLE_CLIENT_ID and restart the dev server.')
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {clientId ? (
      <GoogleOAuthProvider clientId={clientId}>
        <App />
      </GoogleOAuthProvider>
    ) : (
      <div style={{ padding: '2rem', textAlign: 'center' }}>
        <h1>Configuration Error</h1>
        <p>VITE_GOOGLE_CLIENT_ID is not configured.</p>
        <p>Please check the browser console for details.</p>
      </div>
    )}
  </StrictMode>,
)
