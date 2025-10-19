import React from 'react'
import { Trash2, Download } from 'lucide-react'
import VoiceInterface from '../components/VoiceInterface'
import MessageList from '../components/MessageList'
import { useVoiceStore } from '../stores/voiceStore'
import { useSettingsStore } from '../stores/settingsStore'
import toast from 'react-hot-toast'

const HomePage: React.FC = () => {
  const { messages, clearMessages } = useVoiceStore()
  const { settings, userLocation } = useSettingsStore()

  const handleClearMessages = () => {
    if (messages.length > 0) {
      clearMessages()
      toast.success('Messages cleared')
    }
  }

  const handleExportChat = () => {
    if (messages.length === 0) {
      toast.error('No messages to export')
      return
    }

    const chatData = {
      timestamp: new Date().toISOString(),
      language: settings.language,
      location: userLocation,
      messages: messages.map(msg => ({
        text: msg.text,
        isUser: msg.isUser,
        timestamp: msg.timestamp,
        intent: msg.intent,
        confidence: msg.confidence,
      })),
    }

    const blob = new Blob([JSON.stringify(chatData, null, 2)], {
      type: 'application/json',
    })
    
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `voice-assistant-chat-${new Date().toISOString().split('T')[0]}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    
    toast.success('Chat exported successfully')
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          Voice Assistant
        </h1>
        <p className="text-gray-600">
          Ask me about government schemes, weather, or anything else!
        </p>
      </div>

      {/* Voice Interface */}
      <div className="card">
        <VoiceInterface />
      </div>

      {/* Messages */}
      {messages.length > 0 && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">
              Conversation
            </h2>
            <div className="flex space-x-2">
              <button
                onClick={handleExportChat}
                className="btn-secondary text-sm flex items-center space-x-1"
              >
                <Download className="w-4 h-4" />
                <span>Export</span>
              </button>
              <button
                onClick={handleClearMessages}
                className="btn-danger text-sm flex items-center space-x-1"
              >
                <Trash2 className="w-4 h-4" />
                <span>Clear</span>
              </button>
            </div>
          </div>
          
          <div className="max-h-96 overflow-y-auto">
            <MessageList />
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Quick Actions
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <button
            onClick={() => useVoiceStore.getState().sendMessage('Tell me about PM Kisan scheme')}
            className="btn-secondary text-left p-4"
          >
            <div className="font-medium">PM Kisan Scheme</div>
            <div className="text-sm text-gray-600">Farmer income support</div>
          </button>
          
          <button
            onClick={() => useVoiceStore.getState().sendMessage('What is the weather today?')}
            className="btn-secondary text-left p-4"
          >
            <div className="font-medium">Weather Information</div>
            <div className="text-sm text-gray-600">Current weather conditions</div>
          </button>
          
          <button
            onClick={() => useVoiceStore.getState().sendMessage('Tell me about Ayushman Bharat')}
            className="btn-secondary text-left p-4"
          >
            <div className="font-medium">Ayushman Bharat</div>
            <div className="text-sm text-gray-600">Health insurance scheme</div>
          </button>
          
          <button
            onClick={() => useVoiceStore.getState().sendMessage('How to apply for MGNREGA?')}
            className="btn-secondary text-left p-4"
          >
            <div className="font-medium">MGNREGA</div>
            <div className="text-sm text-gray-600">Employment guarantee</div>
          </button>
        </div>
      </div>

      {/* Location Status */}
      {settings.enableLocation && (
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-medium text-gray-900">Location Services</h3>
              <p className="text-sm text-gray-600">
                {userLocation 
                  ? `Location enabled (${userLocation.lat.toFixed(2)}, ${userLocation.lon.toFixed(2)})`
                  : 'Location not available'
                }
              </p>
            </div>
            <div className={`w-3 h-3 rounded-full ${
              userLocation ? 'bg-green-500' : 'bg-gray-400'
            }`} />
          </div>
        </div>
      )}

      {/* Tips */}
      <div className="card bg-blue-50 border-blue-200">
        <h3 className="font-medium text-blue-900 mb-2">💡 Tips for better results</h3>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>• Speak clearly and at a moderate pace</li>
          <li>• Ask specific questions about government schemes</li>
          <li>• Enable location for weather information</li>
          <li>• Use your preferred language in settings</li>
        </ul>
      </div>
    </div>
  )
}

export default HomePage
