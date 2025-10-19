import React, { useEffect } from 'react'
import { Routes, Route } from 'react-router-dom'
import { useVoiceStore } from './stores/voiceStore'
import { useSettingsStore } from './stores/settingsStore'
import HomePage from './pages/HomePage'
import SettingsPage from './pages/SettingsPage'
import HistoryPage from './pages/HistoryPage'
import Layout from './components/Layout'
import { registerSW } from 'virtual:pwa-register'

function App() {
  const { initializeVoice } = useVoiceStore()
  const { loadSettings } = useSettingsStore()

  useEffect(() => {
    // Initialize voice recognition
    initializeVoice()
    
    // Load user settings
    loadSettings()
    
    // Register service worker for PWA
    registerSW({
      onNeedRefresh() {
        // Show update notification
        console.log('New content available, please refresh')
      },
      onOfflineReady() {
        console.log('App ready to work offline')
      },
    })
  }, [initializeVoice, loadSettings])

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/history" element={<HistoryPage />} />
      </Routes>
    </Layout>
  )
}

export default App
