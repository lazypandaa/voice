// import React, { useEffect, useRef } from 'react'
// import { User, Bot, Clock, Volume2 } from 'lucide-react'
// import { useVoiceStore, Message } from '../stores/voiceStore'
// import { useSettingsStore } from '../stores/settingsStore'

// const MessageList: React.FC = () => {
//   const { messages, playAudio, isPlaying } = useVoiceStore()
//   const { settings } = useSettingsStore()
//   const messagesEndRef = useRef<HTMLDivElement>(null)

//   // Auto-scroll to bottom when new messages arrive
//   useEffect(() => {
//     messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
//   }, [messages])

//   const formatTime = (timestamp: Date) => {
//     return new Intl.DateTimeFormat('en-US', {
//       hour: '2-digit',
//       minute: '2-digit',
//     }).format(timestamp)
//   }

//   const getLanguageClass = (language: string) => {
//     const languageMap: Record<string, string> = {
//       hi: 'font-hindi',
//       te: 'font-telugu',
//       ta: 'font-tamil',
//     }
//     return languageMap[language] || ''
//   }

//   const getIntentColor = (intent?: string) => {
//     const intentColors: Record<string, string> = {
//       government_scheme: 'bg-blue-100 text-blue-800',
//       weather: 'bg-green-100 text-green-800',
//       agriculture: 'bg-yellow-100 text-yellow-800',
//       health: 'bg-red-100 text-red-800',
//       education: 'bg-purple-100 text-purple-800',
//       employment: 'bg-indigo-100 text-indigo-800',
//       financial_services: 'bg-pink-100 text-pink-800',
//     }
//     return intentColors[intent || ''] || 'bg-gray-100 text-gray-800'
//   }

//   const getIntentLabel = (intent?: string) => {
//     const intentLabels: Record<string, string> = {
//       government_scheme: 'Government Scheme',
//       weather: 'Weather',
//       agriculture: 'Agriculture',
//       health: 'Health',
//       education: 'Education',
//       employment: 'Employment',
//       financial_services: 'Financial Services',
//       general_question: 'General Question',
//       greeting: 'Greeting',
//       help: 'Help',
//     }
//     return intentLabels[intent || ''] || 'Unknown'
//   }

//   if (messages.length === 0) {
//     return (
//       <div className="flex flex-col items-center justify-center py-12 text-center">
//         <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mb-4">
//           <Bot className="w-8 h-8 text-primary-600" />
//         </div>
//         <h3 className="text-lg font-medium text-gray-900 mb-2">
//           Welcome to Voice Assistant
//         </h3>
//         <p className="text-gray-600 max-w-sm">
//           I'm here to help you with government schemes, weather information, 
//           and other questions. Just tap the microphone and start speaking!
//         </p>
//       </div>
//     )
//   }

//   return (
//     <div className="space-y-4">
//       {messages.map((message: Message) => (
//         <div
//           key={message.id}
//           className={`flex ${message.isUser ? 'justify-end' : 'justify-start'}`}
//         >
//           <div className={`flex max-w-xs lg:max-w-md ${message.isUser ? 'flex-row-reverse' : 'flex-row'}`}>
//             {/* Avatar */}
//             <div className={`flex-shrink-0 ${message.isUser ? 'ml-3' : 'mr-3'}`}>
//               <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
//                 message.isUser ? 'bg-primary-600' : 'bg-gray-200'
//               }`}>
//                 {message.isUser ? (
//                   <User className="w-4 h-4 text-white" />
//                 ) : (
//                   <Bot className="w-4 h-4 text-gray-600" />
//                 )}
//               </div>
//             </div>

//             {/* Message content */}
//             <div className={`flex flex-col ${message.isUser ? 'items-end' : 'items-start'}`}>
//               <div
//                 className={`message-bubble ${
//                   message.isUser ? 'message-user' : 'message-assistant'
//                 } ${getLanguageClass(settings.language)}`}
//               >
//                 <p className="text-sm leading-relaxed">{message.text}</p>
//               </div>

//               {/* Message metadata */}
//               <div className={`flex items-center space-x-2 mt-1 ${
//                 message.isUser ? 'flex-row-reverse space-x-reverse' : 'flex-row'
//               }`}>
//                 <div className="flex items-center space-x-1 text-xs text-gray-500">
//                   <Clock className="w-3 h-3" />
//                   <span>{formatTime(message.timestamp)}</span>
//                 </div>

//                 {/* Intent badge for assistant messages */}
//                 {!message.isUser && message.intent && (
//                   <span className={`px-2 py-1 rounded-full text-xs font-medium ${getIntentColor(message.intent)}`}>
//                     {getIntentLabel(message.intent)}
//                   </span>
//                 )}

//                 {/* Confidence score */}
//                 {!message.isUser && message.confidence && (
//                   <span className="text-xs text-gray-500">
//                     {Math.round(message.confidence * 100)}% confident
//                   </span>
//                 )}

//                 {/* Audio playback for assistant messages */}
//                 {!message.isUser && message.audioUrl && (
//                   <button
//                     onClick={() => playAudio(message.audioUrl!)}
//                     className="p-1 hover:bg-gray-100 rounded"
//                     aria-label="Play audio"
//                   >
//                     <Volume2 className={`w-3 h-3 ${isPlaying ? 'text-primary-600' : 'text-gray-500'}`} />
//                   </button>
//                 )}
//               </div>
//             </div>
//           </div>
//         </div>
//       ))}
      
//       {/* Scroll anchor */}
//       <div ref={messagesEndRef} />
//     </div>
//   )
// }

// export default MessageList
import React, { useEffect, useRef } from 'react'
import { User, Bot, Clock, Volume2 } from 'lucide-react'
import { useVoiceStore, Message } from '../stores/voiceStore'
import { useSettingsStore } from '../stores/settingsStore'

const MessageList: React.FC = () => {
  const { messages, playAudio, isPlaying } = useVoiceStore()
  const { settings } = useSettingsStore()
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // ✅ Safe date formatter (prevents RangeError)
  const formatTime = (timestamp: any) => {
    if (!timestamp) return 'Just now'
    const dateValue = new Date(timestamp)
    if (isNaN(dateValue.getTime())) return 'Just now'

    return new Intl.DateTimeFormat('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(dateValue)
  }

  const getLanguageClass = (language: string) => {
    const languageMap: Record<string, string> = {
      hi: 'font-hindi',
      te: 'font-telugu',
      ta: 'font-tamil',
    }
    return languageMap[language] || ''
  }

  const getIntentColor = (intent?: string) => {
    const intentColors: Record<string, string> = {
      government_scheme: 'bg-blue-100 text-blue-800',
      weather: 'bg-green-100 text-green-800',
      agriculture: 'bg-yellow-100 text-yellow-800',
      health: 'bg-red-100 text-red-800',
      education: 'bg-purple-100 text-purple-800',
      employment: 'bg-indigo-100 text-indigo-800',
      financial_services: 'bg-pink-100 text-pink-800',
    }
    return intentColors[intent || ''] || 'bg-gray-100 text-gray-800'
  }

  const getIntentLabel = (intent?: string) => {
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
    return intentLabels[intent || ''] || 'Unknown'
  }

  if (messages.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mb-4">
          <Bot className="w-8 h-8 text-primary-600" />
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          Welcome to Voice Assistant
        </h3>
        <p className="text-gray-600 max-w-sm">
          I'm here to help you with government schemes, weather information, 
          and other questions. Just tap the microphone and start speaking!
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {messages.map((message: Message) => (
        <div
          key={message.id}
          className={`flex ${message.isUser ? 'justify-end' : 'justify-start'}`}
        >
          <div className={`flex max-w-xs lg:max-w-md ${message.isUser ? 'flex-row-reverse' : 'flex-row'}`}>
            {/* Avatar */}
            <div className={`flex-shrink-0 ${message.isUser ? 'ml-3' : 'mr-3'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                message.isUser ? 'bg-primary-600' : 'bg-gray-200'
              }`}>
                {message.isUser ? (
                  <User className="w-4 h-4 text-white" />
                ) : (
                  <Bot className="w-4 h-4 text-gray-600" />
                )}
              </div>
            </div>

            {/* Message content */}
            <div className={`flex flex-col ${message.isUser ? 'items-end' : 'items-start'}`}>
              <div
                className={`message-bubble ${
                  message.isUser ? 'message-user' : 'message-assistant'
                } ${getLanguageClass(settings.language)}`}
              >
                <p className="text-sm leading-relaxed">{message.text}</p>
              </div>

              {/* Message metadata */}
              <div className={`flex items-center space-x-2 mt-1 ${
                message.isUser ? 'flex-row-reverse space-x-reverse' : 'flex-row'
              }`}>
                <div className="flex items-center space-x-1 text-xs text-gray-500">
                  <Clock className="w-3 h-3" />
                  <span>{formatTime(message.timestamp)}</span>
                </div>

                {/* Intent badge for assistant messages */}
                {!message.isUser && message.intent && (
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getIntentColor(message.intent)}`}>
                    {getIntentLabel(message.intent)}
                  </span>
                )}

                {/* Confidence score */}
                {!message.isUser && message.confidence && (
                  <span className="text-xs text-gray-500">
                    {Math.round(message.confidence * 100)}% confident
                  </span>
                )}

                {/* Audio playback for assistant messages */}
                {!message.isUser && message.audioUrl && (
                  <button
                    onClick={() => playAudio(message.audioUrl!)}
                    className="p-1 hover:bg-gray-100 rounded"
                    aria-label="Play audio"
                  >
                    <Volume2 className={`w-3 h-3 ${isPlaying ? 'text-primary-600' : 'text-gray-500'}`} />
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      ))}
      
      {/* Scroll anchor */}
      <div ref={messagesEndRef} />
    </div>
  )
}

export default MessageList
