# Deployment Guide

This guide covers deploying the Voice Assistant for Rural India in different environments.

## Prerequisites

- Docker and Docker Compose
- OpenAI API key
- Weather API key (OpenWeatherMap)
- Domain name (for production)
- SSL certificates (for production)

## Quick Start (Development)

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd voice-assistant
   cp env.example .env
   ```

2. **Configure environment**:
   Edit `.env` file with your API keys:
   ```bash
   OPENAI_API_KEY=your_openai_api_key_here
   WEATHER_API_KEY=your_openweathermap_api_key_here
   ```

3. **Start services**:
   ```bash
   docker-compose up -d
   ```

4. **Access the application**:
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - Monitoring: http://localhost:3001 (Grafana)

## Production Deployment

### 1. Infrastructure Setup

#### Option A: Cloud Provider (AWS/GCP/Azure)

**AWS Setup**:
```bash
# Create EKS cluster
eksctl create cluster --name voice-assistant --region us-west-2

# Create RDS PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier voice-assistant-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --master-username voice_user \
  --master-user-password <secure-password>

# Create ElastiCache Redis instance
aws elasticache create-cache-cluster \
  --cache-cluster-id voice-assistant-redis \
  --cache-node-type cache.t3.micro \
  --engine redis
```

**GCP Setup**:
```bash
# Create GKE cluster
gcloud container clusters create voice-assistant \
  --zone us-central1-a \
  --num-nodes 3

# Create Cloud SQL PostgreSQL
gcloud sql instances create voice-assistant-db \
  --database-version POSTGRES_15 \
  --tier db-f1-micro

# Create Memorystore Redis
gcloud redis instances create voice-assistant-redis \
  --size 1 \
  --region us-central1
```

#### Option B: Self-Hosted (VPS/Dedicated Server)

**Server Requirements**:
- CPU: 4+ cores
- RAM: 8GB+
- Storage: 50GB+ SSD
- OS: Ubuntu 20.04+ or CentOS 8+

**Install Docker**:
```bash
# Ubuntu
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. Environment Configuration

Create production environment file:
```bash
cp env.example .env.production
```

Configure production settings:
```bash
# Production Environment
ENVIRONMENT=production
LOG_LEVEL=WARNING

# Database URLs (use managed services)
DATABASE_URL=postgresql://user:password@your-db-host:5432/voice_assistant
REDIS_URL=redis://your-redis-host:6379

# Security
SECRET_KEY=your-very-secure-secret-key
JWT_SECRET=your-jwt-secret

# Domain
VITE_API_BASE_URL=https://your-domain.com
```

### 3. SSL Certificate Setup

**Using Let's Encrypt**:
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Get certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

### 4. Deploy with Docker Compose

```bash
# Use production compose file
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 5. Kubernetes Deployment

**Create namespace**:
```bash
kubectl create namespace voice-assistant
```

**Apply configurations**:
```bash
# Apply all Kubernetes manifests
kubectl apply -f k8s/ -n voice-assistant

# Check deployment status
kubectl get pods -n voice-assistant
kubectl get services -n voice-assistant
```

**Ingress setup**:
```bash
# Install NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Apply ingress configuration
kubectl apply -f k8s/ingress.yaml -n voice-assistant
```

## Monitoring and Maintenance

### 1. Health Checks

**Service health endpoints**:
- Frontend: `http://your-domain.com/health`
- Core Service: `http://your-domain.com/api/health`
- Audio Service: `http://your-domain.com/transcribe/health`
- TTS Service: `http://your-domain.com/synthesize/health`

### 2. Monitoring Setup

**Grafana Dashboard**:
- Access: `http://your-domain.com:3001`
- Default credentials: admin/admin
- Import dashboards from `infrastructure/monitoring/grafana/`

**Prometheus Metrics**:
- Endpoint: `http://your-domain.com:9090`
- Configured to scrape all services

### 3. Log Management

**View logs**:
```bash
# Docker Compose
docker-compose logs -f [service-name]

# Kubernetes
kubectl logs -f deployment/[service-name] -n voice-assistant
```

**Log aggregation** (optional):
```bash
# Install ELK Stack
docker-compose -f docker-compose.logging.yml up -d
```

### 4. Backup Strategy

**Database backup**:
```bash
# PostgreSQL backup
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql

# Automated backup script
#!/bin/bash
pg_dump $DATABASE_URL | gzip > /backups/voice_assistant_$(date +%Y%m%d_%H%M%S).sql.gz
find /backups -name "*.sql.gz" -mtime +7 -delete
```

**Vector database backup**:
```bash
# ChromaDB backup
docker exec vector-db tar -czf /backup/chroma_backup.tar.gz /chroma/chroma
```

## Scaling

### Horizontal Scaling

**Kubernetes HPA**:
```bash
# Apply horizontal pod autoscaler
kubectl apply -f k8s/hpa.yaml -n voice-assistant
```

**Load balancer configuration**:
```yaml
# nginx.conf upstream configuration
upstream core_service {
    server core-service-1:8000;
    server core-service-2:8000;
    server core-service-3:8000;
}
```

### Vertical Scaling

**Resource limits** (Kubernetes):
```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "250m"
  limits:
    memory: "1Gi"
    cpu: "500m"
```

## Security

### 1. Network Security

**Firewall rules**:
```bash
# Allow only necessary ports
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS
ufw enable
```

**Docker network isolation**:
```yaml
networks:
  voice-assistant-network:
    driver: bridge
    internal: false
```

### 2. Application Security

**Environment variables**:
- Use secrets management (AWS Secrets Manager, HashiCorp Vault)
- Never commit API keys to version control
- Rotate secrets regularly

**API security**:
- Rate limiting enabled
- CORS properly configured
- Input validation and sanitization

### 3. Data Security

**Database security**:
- Use strong passwords
- Enable SSL connections
- Regular security updates
- Backup encryption

## Troubleshooting

### Common Issues

**Service not starting**:
```bash
# Check logs
docker-compose logs [service-name]

# Check resource usage
docker stats

# Restart service
docker-compose restart [service-name]
```

**Database connection issues**:
```bash
# Test connection
docker exec -it postgres psql -U voice_user -d voice_assistant

# Check database status
docker-compose exec postgres pg_isready
```

**Memory issues**:
```bash
# Check memory usage
free -h
docker stats

# Increase swap if needed
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### Performance Optimization

**Database optimization**:
```sql
-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM conversations WHERE user_id = 'user123';

-- Create additional indexes if needed
CREATE INDEX CONCURRENTLY idx_conversations_user_created 
ON conversations(user_id, created_at);
```

**Caching optimization**:
```bash
# Redis memory optimization
redis-cli CONFIG SET maxmemory 1gb
redis-cli CONFIG SET maxmemory-policy allkeys-lru
```

## Maintenance

### Regular Tasks

**Weekly**:
- Check service health
- Review logs for errors
- Update dependencies
- Backup databases

**Monthly**:
- Security updates
- Performance review
- Capacity planning
- Disaster recovery test

**Quarterly**:
- Full system backup
- Security audit
- Performance optimization
- Documentation update
