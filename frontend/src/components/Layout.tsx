import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Mic, Settings, History, Home } from 'lucide-react'
import { useVoiceStore } from '../stores/voiceStore'
import { useSettingsStore } from '../stores/settingsStore'

interface LayoutProps {
  children: React.ReactNode
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const location = useLocation()
  const { isRecording, isProcessing } = useVoiceStore()
  const { settings } = useSettingsStore()

  const navigation = [
    { path: '/', icon: Home, label: 'Home' },
    { path: '/history', icon: History, label: 'History' },
    { path: '/settings', icon: Settings, label: 'Settings' },
  ]

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-4xl mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
                <Mic className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-lg font-semibold text-gray-900">
                  Voice Assistant
                </h1>
                <p className="text-sm text-gray-500">
                  For Rural India
                </p>
              </div>
            </div>
            
            {/* Status indicators */}
            <div className="flex items-center space-x-2">
              {isRecording && (
                <div className="flex items-center space-x-1 text-red-600">
                  <div className="w-2 h-2 bg-red-600 rounded-full animate-pulse" />
                  <span className="text-sm font-medium">Recording</span>
                </div>
              )}
              {isProcessing && (
                <div className="flex items-center space-x-1 text-yellow-600">
                  <div className="w-2 h-2 bg-yellow-600 rounded-full animate-pulse" />
                  <span className="text-sm font-medium">Processing</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 max-w-4xl mx-auto w-full px-4 py-6">
        {children}
      </main>

      {/* Bottom navigation */}
      <nav className="bg-white border-t border-gray-200 sticky bottom-0 z-50">
        <div className="max-w-4xl mx-auto px-4">
          <div className="flex items-center justify-around py-2">
            {navigation.map((item) => {
              const Icon = item.icon
              const isActive = location.pathname === item.path
              
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex flex-col items-center py-2 px-3 rounded-lg transition-colors duration-200 ${
                    isActive
                      ? 'text-primary-600 bg-primary-50'
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                  }`}
                >
                  <Icon className="w-5 h-5 mb-1" />
                  <span className="text-xs font-medium">{item.label}</span>
                </Link>
              )
            })}
          </div>
        </div>
      </nav>

      {/* PWA Install prompt */}
      {settings.enableNotifications && (
        <div className="fixed bottom-20 left-4 right-4 z-40">
          <div className="bg-primary-600 text-white p-4 rounded-lg shadow-lg">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-medium">Install Voice Assistant</h3>
                <p className="text-sm opacity-90">
                  Get quick access and work offline
                </p>
              </div>
              <button className="bg-white text-primary-600 px-3 py-1 rounded text-sm font-medium">
                Install
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Layout
