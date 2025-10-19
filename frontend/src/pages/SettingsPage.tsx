import React from 'react'
import { Save, RotateCcw, MapPin, MapPinOff } from 'lucide-react'
import { useSettingsStore, LANGUAGE_OPTIONS, VOICE_OPTIONS, THEME_OPTIONS, FONT_SIZE_OPTIONS } from '../stores/settingsStore'
import toast from 'react-hot-toast'

const SettingsPage: React.FC = () => {
  const {
    settings,
    isLocationEnabled,
    userLocation,
    updateSettings,
    resetSettings,
    requestLocation,
    clearLocation,
  } = useSettingsStore()

  const handleSaveSettings = () => {
    // Settings are automatically saved by Zustand persist
    toast.success('Settings saved successfully')
  }

  const handleResetSettings = () => {
    if (confirm('Are you sure you want to reset all settings to default?')) {
      resetSettings()
      toast.success('Settings reset to default')
    }
  }

  const handleLocationToggle = async () => {
    if (isLocationEnabled) {
      clearLocation()
      toast.success('Location disabled')
    } else {
      try {
        await requestLocation()
        toast.success('Location enabled')
      } catch (error) {
        toast.error(error instanceof Error ? error.message : 'Failed to get location')
      }
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          Settings
        </h1>
        <p className="text-gray-600">
          Customize your voice assistant experience
        </p>
      </div>

      {/* Language Settings */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Language & Voice
        </h3>
        
        <div className="space-y-4">
          {/* Language Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Preferred Language
            </label>
            <select
              value={settings.language}
              onChange={(e) => updateSettings({ language: e.target.value })}
              className="input-field"
            >
              {LANGUAGE_OPTIONS.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.nativeName} ({lang.name})
                </option>
              ))}
            </select>
          </div>

          {/* Voice Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Voice
            </label>
            <select
              value={settings.voice}
              onChange={(e) => updateSettings({ voice: e.target.value })}
              className="input-field"
            >
              {VOICE_OPTIONS.map((voice) => (
                <option key={voice.code} value={voice.code}>
                  {voice.name} - {voice.description}
                </option>
              ))}
            </select>
          </div>

          {/* Auto-play */}
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Auto-play responses
              </label>
              <p className="text-xs text-gray-500">
                Automatically play audio responses
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.autoPlay}
              onChange={(e) => updateSettings({ autoPlay: e.target.checked })}
              className="w-4 h-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
            />
          </div>
        </div>
      </div>

      {/* Appearance Settings */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Appearance
        </h3>
        
        <div className="space-y-4">
          {/* Theme Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Theme
            </label>
            <div className="grid grid-cols-3 gap-2">
              {THEME_OPTIONS.map((theme) => (
                <button
                  key={theme.code}
                  onClick={() => updateSettings({ theme: theme.code as any })}
                  className={`p-3 rounded-lg border text-sm font-medium transition-colors ${
                    settings.theme === theme.code
                      ? 'border-primary-500 bg-primary-50 text-primary-700'
                      : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
                  }`}
                >
                  {theme.name}
                </button>
              ))}
            </div>
          </div>

          {/* Font Size */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Font Size
            </label>
            <div className="grid grid-cols-3 gap-2">
              {FONT_SIZE_OPTIONS.map((size) => (
                <button
                  key={size.code}
                  onClick={() => updateSettings({ fontSize: size.code as any })}
                  className={`p-3 rounded-lg border text-sm font-medium transition-colors ${
                    settings.fontSize === size.code
                      ? 'border-primary-500 bg-primary-50 text-primary-700'
                      : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
                  }`}
                >
                  {size.name}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Location Settings */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Location Services
        </h3>
        
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Enable Location
              </label>
              <p className="text-xs text-gray-500">
                Allow location access for weather and local information
              </p>
            </div>
            <button
              onClick={handleLocationToggle}
              className={`flex items-center space-x-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                isLocationEnabled
                  ? 'bg-green-100 text-green-700 hover:bg-green-200'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {isLocationEnabled ? (
                <>
                  <MapPin className="w-4 h-4" />
                  <span>Enabled</span>
                </>
              ) : (
                <>
                  <MapPinOff className="w-4 h-4" />
                  <span>Enable</span>
                </>
              )}
            </button>
          </div>

          {userLocation && (
            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-sm text-gray-600">
                <strong>Current Location:</strong> {userLocation.lat.toFixed(4)}, {userLocation.lon.toFixed(4)}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Privacy & Data Settings */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Privacy & Data
        </h3>
        
        <div className="space-y-4">
          {/* Notifications */}
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Notifications
              </label>
              <p className="text-xs text-gray-500">
                Show notifications and updates
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.enableNotifications}
              onChange={(e) => updateSettings({ enableNotifications: e.target.checked })}
              className="w-4 h-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
            />
          </div>

          {/* Cache */}
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Enable Caching
              </label>
              <p className="text-xs text-gray-500">
                Cache responses for faster access
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.cacheEnabled}
              onChange={(e) => updateSettings({ cacheEnabled: e.target.checked })}
              className="w-4 h-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
            />
          </div>

          {/* Offline Mode */}
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Offline Mode
              </label>
              <p className="text-xs text-gray-500">
                Work without internet connection
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.offlineMode}
              onChange={(e) => updateSettings({ offlineMode: e.target.checked })}
              className="w-4 h-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
            />
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex space-x-3">
        <button
          onClick={handleSaveSettings}
          className="btn-primary flex items-center space-x-2 flex-1"
        >
          <Save className="w-4 h-4" />
          <span>Save Settings</span>
        </button>
        
        <button
          onClick={handleResetSettings}
          className="btn-secondary flex items-center space-x-2"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Reset</span>
        </button>
      </div>

      {/* App Info */}
      <div className="card bg-gray-50">
        <h3 className="font-medium text-gray-900 mb-2">App Information</h3>
        <div className="text-sm text-gray-600 space-y-1">
          <p>Version: 1.0.0</p>
          <p>Build: Production</p>
          <p>Last Updated: {new Date().toLocaleDateString()}</p>
        </div>
      </div>
    </div>
  )
}

export default SettingsPage
