# Voice Assistant for Rural India

A production-ready voice assistant designed to bridge information gaps in rural India through reliable, low-latency voice interactions.

## Architecture Overview

This system implements a microservices architecture with the following components:

- **Frontend**: React PWA with voice interface
- **Backend Services**: FastAPI microservices for audio processing, core logic, and TTS
- **Databases**: PostgreSQL (user data), Redis (caching), Vector DB (knowledge base)
- **Infrastructure**: Docker containers orchestrated with Kubernetes

## Key Features

- 🎤 Voice-to-text and text-to-speech in local dialects
- 🏛️ Government scheme information via RAG system
- ⚡ Sub-2-second response times with intelligent caching
- 📱 Progressive Web App for offline functionality
- 🔒 Production-grade security and monitoring

## Quick Start

1. **Development Environment**:
   ```bash
   # Start all services
   docker-compose up -d
   
   # Install frontend dependencies
   cd frontend && npm install && npm run dev
   ```

2. **Production Deployment**:
   ```bash
   # Deploy to Kubernetes
   kubectl apply -f k8s/
   ```

## Project Structure

```
├── frontend/                 # React PWA
├── backend/
│   ├── audio-service/        # Audio processing microservice
│   ├── core-service/         # Main logic microservice
│   ├── tts-service/          # Text-to-speech microservice
│   └── scraper-service/      # Government data scraper
├── infrastructure/
│   ├── docker/              # Docker configurations
│   ├── k8s/                 # Kubernetes manifests
│   └── terraform/           # Infrastructure as code
├── databases/
│   ├── postgres/            # Database schemas and migrations
│   └── redis/               # Cache configurations
└── docs/                    # Documentation
```

## Production Principles

- **Reliability**: 24/7 availability with graceful fallbacks
- **Low Latency**: Optimized for sub-2-second responses
- **Cost Efficiency**: Intelligent caching to minimize API calls
- **Scalability**: Designed to scale from 100 to 1M users
- **Data Accuracy**: Official government sources only

## Development Phases

1. **Phase 1**: Cloud foundation and core API
2. **Phase 2**: RAG knowledge base implementation
3. **Phase 3**: Frontend polish and PWA conversion
4. **Phase 4**: Optimization and monitoring

## Contributing

Please read our [Contributing Guidelines](docs/CONTRIBUTING.md) before submitting PRs.

## License

MIT License - see [LICENSE](LICENSE) for details.
# voice
