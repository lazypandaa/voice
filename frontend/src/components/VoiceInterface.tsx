import React, { useRef, useEffect } from 'react'
import { Mic, MicOff, Volume2, VolumeX, Loader2 } from 'lucide-react'
import { useVoiceStore } from '../stores/voiceStore'
import { useSettingsStore } from '../stores/settingsStore'
import toast from 'react-hot-toast'

const VoiceInterface: React.FC = () => {
  const {
    isRecording,
    isProcessing,
    isPlaying,
    startRecording,
    stopRecording,
    stopAudio,
    error,
    setError,
  } = useVoiceStore()
  
  const { settings } = useSettingsStore()
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Clear error after 5 seconds
  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => setError(null), 5000)
      return () => clearTimeout(timer)
    }
  }, [error, setError])

  const handleVoiceButtonClick = () => {
    if (isRecording) {
      stopRecording()
    } else if (!isProcessing) {
      startRecording()
    }
  }

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      // Process audio file
      const reader = new FileReader()
      reader.onload = async (e) => {
        const arrayBuffer = e.target?.result as ArrayBuffer
        const audioBlob = new Blob([arrayBuffer], { type: file.type })
        
        try {
          await useVoiceStore.getState().processAudio(audioBlob)
        } catch (error) {
          toast.error('Failed to process audio file')
        }
      }
      reader.readAsArrayBuffer(file)
    }
  }

  const getButtonClass = () => {
    if (isRecording) return 'voice-button recording'
    if (isProcessing) return 'voice-button processing'
    return 'voice-button'
  }

  const getButtonIcon = () => {
    if (isProcessing) return <Loader2 className="w-8 h-8 animate-spin" />
    if (isRecording) return <MicOff className="w-8 h-8" />
    return <Mic className="w-8 h-8" />
  }

  return (
    <div className="flex flex-col items-center space-y-6">
      {/* Voice Button */}
      <div className="relative">
        <button
          onClick={handleVoiceButtonClick}
          disabled={isProcessing}
          className={getButtonClass()}
          aria-label={isRecording ? 'Stop recording' : 'Start recording'}
        >
          {getButtonIcon()}
        </button>
        
        {/* Recording indicator */}
        {isRecording && (
          <div className="absolute -inset-4 rounded-full border-4 border-red-500 animate-ping opacity-75" />
        )}
      </div>

      {/* Status text */}
      <div className="text-center">
        {isRecording && (
          <p className="text-red-600 font-medium animate-pulse">
            Listening... Speak now
          </p>
        )}
        {isProcessing && (
          <p className="text-yellow-600 font-medium">
            Processing your request...
          </p>
        )}
        {!isRecording && !isProcessing && (
          <p className="text-gray-600">
            Tap the microphone to start speaking
          </p>
        )}
      </div>

      {/* Audio controls */}
      {isPlaying && (
        <div className="flex items-center space-x-4 bg-gray-100 rounded-lg p-3">
          <Volume2 className="w-5 h-5 text-primary-600 animate-pulse" />
          <span className="text-sm text-gray-700">Playing response...</span>
          <button
            onClick={stopAudio}
            className="p-1 hover:bg-gray-200 rounded"
            aria-label="Stop audio"
          >
            <VolumeX className="w-4 h-4 text-gray-600" />
          </button>
        </div>
      )}

      {/* Error message */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 max-w-sm">
          <p className="text-red-800 text-sm">{error}</p>
        </div>
      )}

      {/* Alternative input methods */}
      <div className="flex flex-col items-center space-y-3">
        <div className="text-sm text-gray-500">Or try these options:</div>
        
        <div className="flex space-x-3">
          {/* File upload */}
          <button
            onClick={() => fileInputRef.current?.click()}
            className="btn-secondary text-sm"
            disabled={isProcessing}
          >
            Upload Audio
          </button>
          
          <input
            ref={fileInputRef}
            type="file"
            accept="audio/*"
            onChange={handleFileUpload}
            className="hidden"
          />

          {/* Text input (for testing) */}
          <button
            onClick={() => {
              const text = prompt('Enter your message:')
              if (text) {
                useVoiceStore.getState().sendMessage(text)
              }
            }}
            className="btn-secondary text-sm"
            disabled={isProcessing}
          >
            Type Message
          </button>
        </div>
      </div>

      {/* Language indicator */}
      <div className="text-xs text-gray-500">
        Language: {settings.language.toUpperCase()}
      </div>

      {/* Quick actions */}
      <div className="grid grid-cols-2 gap-3 w-full max-w-sm">
        <button
          onClick={() => useVoiceStore.getState().sendMessage('What government schemes are available?')}
          className="btn-secondary text-sm py-2"
          disabled={isProcessing}
        >
          Government Schemes
        </button>
        <button
          onClick={() => useVoiceStore.getState().sendMessage('What is the weather today?')}
          className="btn-secondary text-sm py-2"
          disabled={isProcessing}
        >
          Weather
        </button>
      </div>
    </div>
  )
}

export default VoiceInterface
