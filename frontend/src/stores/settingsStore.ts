import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface Settings {
  language: string
  voice: string
  autoPlay: boolean
  theme: 'light' | 'dark' | 'auto'
  fontSize: 'small' | 'medium' | 'large'
  enableLocation: boolean
  enableNotifications: boolean
  cacheEnabled: boolean
  offlineMode: boolean
}

export interface SettingsState {
  settings: Settings
  isLocationEnabled: boolean
  userLocation: { lat: number; lon: number } | null
  
  // Actions
  updateSettings: (updates: Partial<Settings>) => void
  loadSettings: () => void
  resetSettings: () => void
  requestLocation: () => Promise<void>
  clearLocation: () => void
}

const defaultSettings: Settings = {
  language: 'en',
  voice: 'alloy',
  autoPlay: true,
  theme: 'auto',
  fontSize: 'medium',
  enableLocation: false,
  enableNotifications: true,
  cacheEnabled: true,
  offlineMode: false,
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set, get) => ({
      settings: defaultSettings,
      isLocationEnabled: false,
      userLocation: null,

      updateSettings: (updates: Partial<Settings>) => {
        set((state) => ({
          settings: { ...state.settings, ...updates },
        }))
      },

      loadSettings: () => {
        // Settings are automatically loaded by persist middleware
        // This function can be used for additional initialization
        const { settings } = get()
        
        // Apply theme
        if (settings.theme === 'dark' || 
            (settings.theme === 'auto' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
          document.documentElement.classList.add('dark')
        } else {
          document.documentElement.classList.remove('dark')
        }
        
        // Apply font size
        const fontSizeMap = {
          small: '14px',
          medium: '16px',
          large: '18px',
        }
        document.documentElement.style.fontSize = fontSizeMap[settings.fontSize]
      },

      resetSettings: () => {
        set({
          settings: defaultSettings,
          isLocationEnabled: false,
          userLocation: null,
        })
      },

      requestLocation: async () => {
        if (!navigator.geolocation) {
          throw new Error('Geolocation is not supported by this browser')
        }

        return new Promise<void>((resolve, reject) => {
          navigator.geolocation.getCurrentPosition(
            (position) => {
              const location = {
                lat: position.coords.latitude,
                lon: position.coords.longitude,
              }
              
              set({
                userLocation: location,
                isLocationEnabled: true,
              })
              
              resolve()
            },
            (error) => {
              let errorMessage = 'Failed to get location'
              
              switch (error.code) {
                case error.PERMISSION_DENIED:
                  errorMessage = 'Location access denied by user'
                  break
                case error.POSITION_UNAVAILABLE:
                  errorMessage = 'Location information unavailable'
                  break
                case error.TIMEOUT:
                  errorMessage = 'Location request timed out'
                  break
              }
              
              set({
                isLocationEnabled: false,
                userLocation: null,
              })
              
              reject(new Error(errorMessage))
            },
            {
              enableHighAccuracy: true,
              timeout: 10000,
              maximumAge: 300000, // 5 minutes
            }
          )
        })
      },

      clearLocation: () => {
        set({
          userLocation: null,
          isLocationEnabled: false,
        })
      },
    }),
    {
      name: 'settings-store',
      partialize: (state) => ({
        settings: state.settings,
        userLocation: state.userLocation,
      }),
    }
  )
)

// Language options for the voice assistant
export const LANGUAGE_OPTIONS = [
  { code: 'en', name: 'English', nativeName: 'English' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी' },
  { code: 'te', name: 'Telugu', nativeName: 'తెలుగు' },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்' },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা' },
  { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી' },
  { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ' },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം' },
  { code: 'mr', name: 'Marathi', nativeName: 'मराठी' },
  { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ' },
  { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ' },
  { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া' },
  { code: 'ne', name: 'Nepali', nativeName: 'नेपाली' },
  { code: 'ur', name: 'Urdu', nativeName: 'اردو' },
]

// Voice options for TTS
export const VOICE_OPTIONS = [
  { code: 'alloy', name: 'Alloy', description: 'Neutral, clear voice' },
  { code: 'echo', name: 'Echo', description: 'Warm, friendly voice' },
  { code: 'fable', name: 'Fable', description: 'Expressive, storytelling voice' },
  { code: 'onyx', name: 'Onyx', description: 'Deep, authoritative voice' },
  { code: 'nova', name: 'Nova', description: 'Young, energetic voice' },
  { code: 'shimmer', name: 'Shimmer', description: 'Soft, gentle voice' },
]

// Theme options
export const THEME_OPTIONS = [
  { code: 'light', name: 'Light' },
  { code: 'dark', name: 'Dark' },
  { code: 'auto', name: 'Auto' },
]

// Font size options
export const FONT_SIZE_OPTIONS = [
  { code: 'small', name: 'Small', size: '14px' },
  { code: 'medium', name: 'Medium', size: '16px' },
  { code: 'large', name: 'Large', size: '18px' },
]
