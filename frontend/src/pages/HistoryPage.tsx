import React, { useState, useEffect } from 'react'
import { Calendar, Clock, MessageSquare, Filter, Download, Trash2 } from 'lucide-react'
import { useVoiceStore, Message } from '../stores/voiceStore'
import { useSettingsStore } from '../stores/settingsStore'
import toast from 'react-hot-toast'

const HistoryPage: React.FC = () => {
  const { messages } = useVoiceStore()
  const { settings } = useSettingsStore()
  const [filteredMessages, setFilteredMessages] = useState<Message[]>([])
  const [dateFilter, setDateFilter] = useState<string>('all')
  const [intentFilter, setIntentFilter] = useState<string>('all')

  useEffect(() => {
    filterMessages()
  }, [messages, dateFilter, intentFilter])

  const filterMessages = () => {
    let filtered = [...messages]

    // Filter by date
    if (dateFilter !== 'all') {
      const now = new Date()
      const filterDate = new Date()
      
      switch (dateFilter) {
        case 'today':
          filterDate.setHours(0, 0, 0, 0)
          break
        case 'week':
          filterDate.setDate(now.getDate() - 7)
          break
        case 'month':
          filterDate.setMonth(now.getMonth() - 1)
          break
      }
      
      filtered = filtered.filter(msg => msg.timestamp >= filterDate)
    }

    // Filter by intent
    if (intentFilter !== 'all') {
      filtered = filtered.filter(msg => msg.intent === intentFilter)
    }

    setFilteredMessages(filtered)
  }

  const getUniqueIntents = () => {
    const intents = messages
      .filter(msg => msg.intent)
      .map(msg => msg.intent!)
    return [...new Set(intents)]
  }

  const getIntentLabel = (intent: string) => {
    const intentLabels: Record<string, string> = {
      government_scheme: 'Government Scheme',
      weather: 'Weather',
      agriculture: 'Agriculture',
      health: 'Health',
      education: 'Education',
      employment: 'Employment',
      financial_services: 'Financial Services',
      general_question: 'General Question',
      greeting: 'Greeting',
      help: 'Help',
    }
    return intentLabels[intent] || intent
  }

  const getIntentColor = (intent: string) => {
    const intentColors: Record<string, string> = {
      government_scheme: 'bg-blue-100 text-blue-800',
      weather: 'bg-green-100 text-green-800',
      agriculture: 'bg-yellow-100 text-yellow-800',
      health: 'bg-red-100 text-red-800',
      education: 'bg-purple-100 text-purple-800',
      employment: 'bg-indigo-100 text-indigo-800',
      financial_services: 'bg-pink-100 text-pink-800',
    }
    return intentColors[intent] || 'bg-gray-100 text-gray-800'
  }

  const formatDate = (date: Date) => {
    return new Intl.DateTimeFormat('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    }).format(date)
  }

  const formatTime = (date: Date) => {
    return new Intl.DateTimeFormat('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(date)
  }

  const exportHistory = () => {
    if (filteredMessages.length === 0) {
      toast.error('No messages to export')
      return
    }

    const historyData = {
      exportDate: new Date().toISOString(),
      filters: {
        date: dateFilter,
        intent: intentFilter,
      },
      totalMessages: filteredMessages.length,
      messages: filteredMessages.map(msg => ({
        text: msg.text,
        isUser: msg.isUser,
        timestamp: msg.timestamp,
        intent: msg.intent,
        confidence: msg.confidence,
      })),
    }

    const blob = new Blob([JSON.stringify(historyData, null, 2)], {
      type: 'application/json',
    })
    
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `voice-assistant-history-${new Date().toISOString().split('T')[0]}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    
    toast.success('History exported successfully')
  }

  const clearHistory = () => {
    if (confirm('Are you sure you want to clear all conversation history?')) {
      useVoiceStore.getState().clearMessages()
      toast.success('History cleared')
    }
  }

  const groupMessagesByDate = (messages: Message[]) => {
    const groups: Record<string, Message[]> = {}
    
    messages.forEach(msg => {
      const dateKey = formatDate(msg.timestamp)
      if (!groups[dateKey]) {
        groups[dateKey] = []
      }
      groups[dateKey].push(msg)
    })
    
    return groups
  }

  const groupedMessages = groupMessagesByDate(filteredMessages)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          Conversation History
        </h1>
        <p className="text-gray-600">
          View and manage your past conversations
        </p>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="flex items-center space-x-2 mb-4">
          <Filter className="w-5 h-5 text-gray-600" />
          <h3 className="text-lg font-semibold text-gray-900">Filters</h3>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Date Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Date Range
            </label>
            <select
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="input-field"
            >
              <option value="all">All Time</option>
              <option value="today">Today</option>
              <option value="week">Last 7 Days</option>
              <option value="month">Last 30 Days</option>
            </select>
          </div>

          {/* Intent Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Intent Type
            </label>
            <select
              value={intentFilter}
              onChange={(e) => setIntentFilter(e.target.value)}
              className="input-field"
            >
              <option value="all">All Intents</option>
              {getUniqueIntents().map(intent => (
                <option key={intent} value={intent}>
                  {getIntentLabel(intent)}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card text-center">
          <div className="text-2xl font-bold text-primary-600">
            {filteredMessages.length}
          </div>
          <div className="text-sm text-gray-600">Total Messages</div>
        </div>
        
        <div className="card text-center">
          <div className="text-2xl font-bold text-green-600">
            {filteredMessages.filter(msg => msg.isUser).length}
          </div>
          <div className="text-sm text-gray-600">Your Messages</div>
        </div>
        
        <div className="card text-center">
          <div className="text-2xl font-bold text-blue-600">
            {getUniqueIntents().length}
          </div>
          <div className="text-sm text-gray-600">Intent Types</div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex space-x-3">
        <button
          onClick={exportHistory}
          className="btn-primary flex items-center space-x-2 flex-1"
        >
          <Download className="w-4 h-4" />
          <span>Export History</span>
        </button>
        
        <button
          onClick={clearHistory}
          className="btn-danger flex items-center space-x-2"
        >
          <Trash2 className="w-4 h-4" />
          <span>Clear All</span>
        </button>
      </div>

      {/* Messages */}
      {Object.keys(groupedMessages).length === 0 ? (
        <div className="card text-center py-12">
          <MessageSquare className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No messages found
          </h3>
          <p className="text-gray-600">
            {messages.length === 0 
              ? 'Start a conversation to see your history here'
              : 'Try adjusting your filters to see more messages'
            }
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {Object.entries(groupedMessages)
            .sort(([a], [b]) => new Date(b).getTime() - new Date(a).getTime())
            .map(([date, dateMessages]) => (
              <div key={date} className="card">
                <div className="flex items-center space-x-2 mb-4">
                  <Calendar className="w-5 h-5 text-gray-600" />
                  <h3 className="text-lg font-semibold text-gray-900">{date}</h3>
                  <span className="text-sm text-gray-500">
                    ({dateMessages.length} messages)
                  </span>
                </div>
                
                <div className="space-y-3">
                  {dateMessages
                    .sort((a, b) => a.timestamp.getTime() - b.timestamp.getTime())
                    .map((message) => (
                      <div
                        key={message.id}
                        className={`flex ${message.isUser ? 'justify-end' : 'justify-start'}`}
                      >
                        <div className={`max-w-xs lg:max-w-md ${
                          message.isUser ? 'message-user' : 'message-assistant'
                        } message-bubble`}>
                          <p className="text-sm">{message.text}</p>
                          
                          <div className="flex items-center justify-between mt-2">
                            <div className="flex items-center space-x-2">
                              <Clock className="w-3 h-3 text-gray-500" />
                              <span className="text-xs text-gray-500">
                                {formatTime(message.timestamp)}
                              </span>
                            </div>
                            
                            {!message.isUser && message.intent && (
                              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getIntentColor(message.intent)}`}>
                                {getIntentLabel(message.intent)}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            ))}
        </div>
      )}
    </div>
  )
}

export default HistoryPage
