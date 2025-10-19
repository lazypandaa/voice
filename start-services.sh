#!/bin/bash

# Voice Assistant - Start Local Services
echo "🚀 Starting Voice Assistant services locally..."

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

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Load environment variables
if [ -f ".env.local" ]; then
    export $(cat .env.local | grep -v '^#' | xargs)
    print_success "Environment variables loaded"
else
    print_error ".env.local file not found. Run ./run-local.sh first."
    exit 1
fi

# Create PID file directory
mkdir -p pids

# Function to start a service
start_service() {
    local service_name=$1
    local service_dir=$2
    local service_port=$3
    local pid_file="pids/${service_name}.pid"
    
    print_status "Starting $service_name on port $service_port..."
    
    cd "$service_dir"
    nohup python main.py > "../../logs/${service_name}.log" 2>&1 &
    echo $! > "../../$pid_file"
    cd - > /dev/null
    
    # Wait a moment and check if service started
    sleep 2
    if ps -p $(cat "$pid_file") > /dev/null 2>&1; then
        print_success "$service_name started (PID: $(cat $pid_file))"
    else
        print_error "Failed to start $service_name"
        return 1
    fi
}

# Start services in order
print_status "Starting backend services..."

# Start Core Service
start_service "core-service" "backend/core-service" "8000"

# Start Audio Service  
start_service "audio-service" "backend/audio-service" "8001"

# Start TTS Service
start_service "tts-service" "backend/tts-service" "8002"

# Start Scraper Service
start_service "scraper-service" "backend/scraper-service" "8004"

# Start Frontend
print_status "Starting frontend..."
cd frontend
nohup npm run dev > "../logs/frontend.log" 2>&1 &
echo $! > "../pids/frontend.pid"
cd ..

sleep 3
if ps -p $(cat "pids/frontend.pid") > /dev/null 2>&1; then
    print_success "Frontend started (PID: $(cat pids/frontend.pid))"
else
    print_error "Failed to start frontend"
fi

print_success "🎉 All services started!"
print_status "Service URLs:"
print_status "  Frontend: http://localhost:5173"
print_status "  Core API: http://localhost:8000"
print_status "  Audio API: http://localhost:8001"
print_status "  TTS API: http://localhost:8002"
print_status "  Scraper API: http://localhost:8004"
print_status ""
print_status "Logs are available in the logs/ directory"
print_status "To stop services, run: ./stop-services.sh"
