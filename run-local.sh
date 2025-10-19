#!/bin/bash

# Voice Assistant - Local Development Setup
echo "🚀 Setting up Voice Assistant for local development..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python virtual environment exists
if [ ! -d "venv" ]; then
    print_status "Creating Python virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
print_status "Installing Python dependencies..."
pip install --upgrade pip

# Install core service dependencies
print_status "Installing core service dependencies..."
cd backend/core-service
pip install -r requirements.txt
cd ../..

# Install audio service dependencies
print_status "Installing audio service dependencies..."
cd backend/audio-service
pip install -r requirements.txt
cd ../..

# Install TTS service dependencies
print_status "Installing TTS service dependencies..."
cd backend/tts-service
pip install -r requirements.txt
cd ../..

# Install scraper service dependencies
print_status "Installing scraper service dependencies..."
cd backend/scraper-service
pip install -r requirements.txt
cd ../..

# Install frontend dependencies
print_status "Installing frontend dependencies..."
cd frontend
npm install
cd ..

print_success "All dependencies installed!"

# Create local environment file
print_status "Creating local environment configuration..."
cat > .env.local << EOF
# Local Development Configuration
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# Database Configuration (using SQLite for simplicity)
DATABASE_URL=sqlite:///./voice_assistant.db
REDIS_URL=redis://localhost:6379
VECTOR_DB_URL=http://localhost:8003

# API Configuration
API_GATEWAY_URL=http://localhost:8000
VITE_API_BASE_URL=http://localhost:8000

# OpenAI Configuration (you'll need to add your API key)
OPENAI_API_KEY=your_openai_api_key_here

# Weather API Configuration (optional)
WEATHER_API_KEY=your_weather_api_key_here

# Security
SECRET_KEY=dev_secret_key_change_in_production
JWT_SECRET=dev_jwt_secret_change_in_production

# File Storage
MAX_FILE_SIZE_MB=25
AUDIO_STORAGE_PATH=./tmp/audio_files
TTS_STORAGE_PATH=./tmp/tts_audio

# Cache Configuration
CACHE_TTL_SECONDS=3600

# Rate Limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=60
RATE_LIMIT_BURST=10
EOF

print_success "Local environment configuration created!"

# Create necessary directories
print_status "Creating necessary directories..."
mkdir -p tmp/audio_files
mkdir -p tmp/tts_audio
mkdir -p logs

print_success "Directories created!"

print_success "🎉 Local development setup complete!"
print_warning "Don't forget to:"
print_warning "1. Add your OpenAI API key to .env.local"
print_warning "2. Add your weather API key to .env.local (optional)"
print_warning "3. Start Redis server if you want caching: brew install redis && brew services start redis"
print_warning "4. Run './start-services.sh' to start all services"
