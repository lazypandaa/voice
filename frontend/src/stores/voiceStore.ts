import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import toast from 'react-hot-toast'

export interface Message {
  id: string
  text: string
  isUser: boolean
  timestamp: Date
  audioUrl?: string
  intent?: string
  confidence?: number
}

export interface VoiceState {
  isRecording: boolean
  isProcessing: boolean
  isPlaying: boolean
  messages: Message[]
  currentAudio: HTMLAudioElement | null
  recognition: SpeechRecognition | null
  language: string
  error: string | null
  
  // Actions
  initializeVoice: () => void
  startRecording: () => void
  stopRecording: () => void
  processAudio: (audioBlob: Blob) => Promise<void>
  sendMessage: (text: string) => Promise<void>
  playAudio: (url: string) => void
  stopAudio: () => void
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => void
  clearMessages: () => void
  setLanguage: (language: string) => void
  setError: (error: string | null) => void
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const useVoiceStore = create<VoiceState>()(
  persist(
    (set, get) => ({
      isRecording: false,
      isProcessing: false,
      isPlaying: false,
      messages: [],
      currentAudio: null,
      recognition: null,
      language: 'en',
      error: null,

      initializeVoice: () => {
        if (typeof window === 'undefined') return

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
        if (!SpeechRecognition) {
          set({ error: 'Speech recognition not supported in this browser' })
          toast.error('Speech recognition not supported')
          return
        }

        const recognition = new SpeechRecognition()
        recognition.continuous = false
        recognition.interimResults = false
        recognition.lang = get().language

        recognition.onstart = () => {
          set({ isRecording: true, error: null })
          toast.success('Listening...')
        }

        recognition.onresult = (event) => {
          const transcript = event.results[0][0].transcript
          if (transcript.trim()) {
            get().sendMessage(transcript)
          }
        }

        recognition.onerror = (event) => {
          console.error('Speech recognition error:', event.error)
          set({ 
            isRecording: false, 
            error: `Speech recognition error: ${event.error}` 
          })
          toast.error(`Speech recognition error: ${event.error}`)
        }

        recognition.onend = () => {
          set({ isRecording: false })
        }

        set({ recognition })
      },

      startRecording: () => {
        const { recognition, isRecording } = get()
        if (!recognition || isRecording) return

        try {
          recognition.start()
        } catch (error) {
          console.error('Failed to start recording:', error)
          set({ error: 'Failed to start recording' })
          toast.error('Failed to start recording')
        }
      },

      stopRecording: () => {
        const { recognition, isRecording } = get()
        if (!recognition || !isRecording) return

        recognition.stop()
      },

      processAudio: async (audioBlob: Blob) => {
        set({ isProcessing: true, error: null })

        try {
          const formData = new formData()
          formData.append('file', audioBlob, 'audio.wav')
          formData.append('language', get().language)

          const response = await fetch(`${API_BASE_URL}/transcribe`, {
            method: 'POST',
            body: formData,
          })

          if (!response.ok) {
            throw new Error(`Transcription failed: ${response.statusText}`)
          }

          const result = await response.json()
          
          if (result.text) {
            await get().sendMessage(result.text)
          } else {
            throw new Error('No transcription result')
          }
        } catch (error) {
          console.error('Audio processing error:', error)
          set({ error: error instanceof Error ? error.message : 'Audio processing failed' })
          toast.error('Failed to process audio')
        } finally {
          set({ isProcessing: false })
        }
      },

      sendMessage: async (text: string) => {
        const { language } = get()
        
        // Add user message
        get().addMessage({
          text,
          isUser: true,
        })

        set({ isProcessing: true, error: null })

        try {
          const response = await fetch(`${API_BASE_URL}/process-query`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              text,
              user_id: 'user_' + Date.now(), // In production, use proper user ID
              session_id: 'session_' + Date.now(),
              language,
              location: null, // Get from geolocation if needed
            }),
          })

          if (!response.ok) {
            throw new Error(`Request failed: ${response.statusText}`)
          }

          const result = await response.json()
          
          // Add assistant response
          get().addMessage({
            text: result.text,
            isUser: false,
            intent: result.intent,
            confidence: result.confidence,
          })

          // Generate and play audio if TTS is enabled
          if (result.text && get().language !== 'en') {
            await get().generateAndPlayAudio(result.text)
          }
        } catch (error) {
          console.error('Message sending error:', error)
          set({ error: error instanceof Error ? error.message : 'Failed to send message' })
          toast.error('Failed to get response')
          
          // Add error message
          get().addMessage({
            text: 'Sorry, I encountered an error. Please try again.',
            isUser: false,
          })
        } finally {
          set({ isProcessing: false })
        }
      },

      generateAndPlayAudio: async (text: string) => {
        try {
          const formData = new FormData()
          formData.append('text', text)
          formData.append('voice', 'alloy')
          formData.append('language', get().language)

          const response = await fetch(`${API_BASE_URL}/synthesize`, {
            method: 'POST',
            body: formData,
          })

          if (!response.ok) {
            throw new Error('TTS generation failed')
          }

          const result = await response.json()
          
          if (result.audio_url) {
            get().playAudio(result.audio_url)
          }
        } catch (error) {
          console.error('TTS error:', error)
          // Don't show error to user for TTS failures
        }
      },

      playAudio: (url: string) => {
        const { currentAudio, isPlaying } = get()
        
        // Stop current audio if playing
        if (currentAudio && isPlaying) {
          currentAudio.pause()
          currentAudio.currentTime = 0
        }

        const audio = new Audio(url)
        
        audio.onplay = () => set({ isPlaying: true })
        audio.onended = () => set({ isPlaying: false })
        audio.onerror = () => {
          set({ isPlaying: false, error: 'Failed to play audio' })
        }

        set({ currentAudio: audio })
        audio.play()
      },

      stopAudio: () => {
        const { currentAudio } = get()
        if (currentAudio) {
          currentAudio.pause()
          currentAudio.currentTime = 0
          set({ isPlaying: false })
        }
      },

      addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => {
        const newMessage: Message = {
          ...message,
          id: Date.now().toString(),
          timestamp: new Date(),
        }
        
        set((state) => ({
          messages: [...state.messages, newMessage],
        }))
      },

      clearMessages: () => {
        set({ messages: [] })
      },

      setLanguage: (language: string) => {
        set({ language })
        const { recognition } = get()
        if (recognition) {
          recognition.lang = language
        }
      },

      setError: (error: string | null) => {
        set({ error })
      },
    }),
    {
      name: 'voice-store',
      partialize: (state) => ({
        language: state.language,
        messages: state.messages.slice(-10), // Keep only last 10 messages
      }),
    }
  )
)

// Extend Window interface for speech recognition
declare global {
  interface Window {
    SpeechRecognition: typeof SpeechRecognition
    webkitSpeechRecognition: typeof SpeechRecognition
  }
}
