#!/bin/bash

# Voice Assistant Setup Script
# This script sets up the development environment for the Voice Assistant

set -e

echo "🚀 Setting up Voice Assistant for Rural India..."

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

# Check if Docker is installed
check_docker() {
    print_status "Checking Docker installation..."
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        print_status "Visit: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        print_status "Visit: https://docs.docker.com/compose/install/"
        exit 1
    fi
    
    print_success "Docker and Docker Compose are installed"
}

# Check if Node.js is installed (for frontend development)
check_node() {
    print_status "Checking Node.js installation..."
    if ! command -v node &> /dev/null; then
        print_warning "Node.js is not installed. Frontend development will not be available."
        print_status "To install Node.js, visit: https://nodejs.org/"
    else
        print_success "Node.js is installed ($(node --version))"
    fi
}

# Check if Python is installed (for backend development)
check_python() {
    print_status "Checking Python installation..."
    if ! command -v python3 &> /dev/null; then
        print_warning "Python 3 is not installed. Backend development will not be available."
        print_status "To install Python 3, visit: https://python.org/"
    else
        print_success "Python 3 is installed ($(python3 --version))"
    fi
}

# Setup environment file
setup_environment() {
    print_status "Setting up environment configuration..."
    
    if [ ! -f .env ]; then
        if [ -f env.example ]; then
            cp env.example .env
            print_success "Created .env file from env.example"
        else
            print_error "env.example file not found"
            exit 1
        fi
    else
        print_warning ".env file already exists"
    fi
    
    # Check if API keys are configured
    if grep -q "your_openai_api_key_here" .env; then
        print_warning "Please update your API keys in the .env file:"
        print_status "  - OPENAI_API_KEY"
        print_status "  - WEATHER_API_KEY"
        print_status ""
        print_status "You can get these keys from:"
        print_status "  - OpenAI: https://platform.openai.com/api-keys"
        print_status "  - OpenWeatherMap: https://openweathermap.org/api"
    else
        print_success "API keys appear to be configured"
    fi
}

# Install frontend dependencies
install_frontend_deps() {
    print_status "Installing frontend dependencies..."
    
    if [ -d "frontend" ] && command -v npm &> /dev/null; then
        cd frontend
        if [ ! -d "node_modules" ]; then
            npm install
            print_success "Frontend dependencies installed"
        else
            print_warning "Frontend dependencies already installed"
        fi
        cd ..
    else
        print_warning "Skipping frontend dependencies (Node.js not available or frontend directory not found)"
    fi
}

# Install backend dependencies
install_backend_deps() {
    print_status "Installing backend dependencies..."
    
    if command -v python3 &> /dev/null; then
        # Install dependencies for each service
        for service in core-service audio-service tts-service scraper-service; do
            if [ -d "backend/$service" ]; then
                print_status "Installing dependencies for $service..."
                cd "backend/$service"
                if [ -f "requirements.txt" ]; then
                    python3 -m pip install -r requirements.txt
                    print_success "Dependencies installed for $service"
                fi
                cd ../..
            fi
        done
    else
        print_warning "Skipping backend dependencies (Python 3 not available)"
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    directories=(
        "logs"
        "data/postgres"
        "data/redis"
        "data/vector"
        "data/audio"
        "data/tts"
        "backups"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
    done
    
    print_success "Directories created"
}

# Setup database
setup_database() {
    print_status "Setting up database..."
    
    # Start only the database services
    docker-compose up -d postgres redis vector-db
    
    # Wait for services to be ready
    print_status "Waiting for database services to be ready..."
    sleep 10
    
    # Check if services are running
    if docker-compose ps postgres | grep -q "Up"; then
        print_success "PostgreSQL is running"
    else
        print_error "PostgreSQL failed to start"
        exit 1
    fi
    
    if docker-compose ps redis | grep -q "Up"; then
        print_success "Redis is running"
    else
        print_error "Redis failed to start"
        exit 1
    fi
    
    if docker-compose ps vector-db | grep -q "Up"; then
        print_success "Vector database is running"
    else
        print_error "Vector database failed to start"
        exit 1
    fi
}

# Run initial data scraping
run_initial_scraping() {
    print_status "Running initial government data scraping..."
    
    # Start the scraper service
    docker-compose up scraper-service
    
    print_success "Initial data scraping completed"
}

# Start all services
start_services() {
    print_status "Starting all services..."
    
    docker-compose up -d
    
    # Wait for services to be ready
    print_status "Waiting for services to be ready..."
    sleep 15
    
    # Check service health
    print_status "Checking service health..."
    
    services=("frontend" "core-service" "audio-service" "tts-service" "nginx")
    
    for service in "${services[@]}"; do
        if docker-compose ps "$service" | grep -q "Up"; then
            print_success "$service is running"
        else
            print_warning "$service may not be running properly"
        fi
    done
}

# Display access information
show_access_info() {
    print_success "Setup completed successfully!"
    echo ""
    print_status "Access the application at:"
    print_status "  🌐 Frontend: http://localhost:3000"
    print_status "  🔧 API: http://localhost:8000"
    print_status "  📊 Monitoring: http://localhost:3001 (Grafana)"
    print_status "  📈 Metrics: http://localhost:9090 (Prometheus)"
    echo ""
    print_status "Useful commands:"
    print_status "  📋 View logs: docker-compose logs -f [service-name]"
    print_status "  🔄 Restart: docker-compose restart [service-name]"
    print_status "  🛑 Stop all: docker-compose down"
    print_status "  🚀 Start all: docker-compose up -d"
    echo ""
    print_warning "Don't forget to:"
    print_warning "  1. Update API keys in .env file"
    print_warning "  2. Test the voice interface"
    print_warning "  3. Check the monitoring dashboard"
}

# Main setup function
main() {
    echo "🎤 Voice Assistant for Rural India - Setup Script"
    echo "=================================================="
    echo ""
    
    check_docker
    check_node
    check_python
    setup_environment
    create_directories
    install_frontend_deps
    install_backend_deps
    setup_database
    
    # Ask user if they want to run initial scraping
    echo ""
    read -p "Do you want to run initial government data scraping? (y/n): " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        run_initial_scraping
    else
        print_warning "Skipping initial data scraping. You can run it later with: docker-compose up scraper-service"
    fi
    
    start_services
    show_access_info
}

# Run main function
main "$@"
