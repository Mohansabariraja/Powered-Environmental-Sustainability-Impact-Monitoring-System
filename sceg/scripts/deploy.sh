#!/bin/bash

# SCEG Deployment Script
# Deploys the Smart Campus Energy Guardian system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"
DOCKER_COMPOSE_FILE="$PROJECT_ROOT/infra/docker-compose.yml"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if Python is available (for local development)
    if command -v python3 &> /dev/null; then
        log_success "Python 3 is available"
    else
        log_warning "Python 3 is not available (optional for local development)"
    fi
    
    log_success "Prerequisites check completed"
}

create_env_file() {
    if [ ! -f "$ENV_FILE" ]; then
        log_info "Creating .env file..."
        cat > "$ENV_FILE" << EOF
# SCEG Environment Configuration

# OpenAI API Key (optional, for RAG recommendations)
# OPENAI_API_KEY=your_openai_api_key_here

# Demo Configuration
DEMO_SEED=42
SIMULATOR_MODE=random
SIMULATOR_INTERVAL=1.0

# Pipeline Configuration
ANOMALY_WINDOW=50
FORECAST_WINDOW=100
PREDICTION_HORIZON=10
RETRAIN_INTERVAL=50

# Logging
LOG_LEVEL=INFO

# Dashboard
DASHBOARD_PORT=8501
PIPELINE_PORT=8000
EOF
        log_success "Created .env file at $ENV_FILE"
    else
        log_info ".env file already exists"
    fi
}

build_images() {
    log_info "Building Docker images..."
    
    cd "$PROJECT_ROOT"
    
    # Build images
    docker-compose build --no-cache
    
    if [ $? -eq 0 ]; then
        log_success "Docker images built successfully"
    else
        log_error "Failed to build Docker images"
        exit 1
    fi
}

start_services() {
    log_info "Starting SCEG services..."
    
    cd "$PROJECT_ROOT"
    
    # Start services
    docker-compose up -d
    
    # Wait for services to be healthy
    log_info "Waiting for services to be healthy..."
    sleep 10
    
    # Check service health
    check_service_health
    
    log_success "SCEG services started successfully"
}

check_service_health() {
    log_info "Checking service health..."
    
    # Check pipeline service
    if docker-compose ps pipeline | grep -q "healthy"; then
        log_success "Pipeline service is healthy"
    else
        log_warning "Pipeline service health check failed or not implemented"
    fi
    
    # Check dashboard service
    if docker-compose ps dashboard | grep -q "healthy"; then
        log_success "Dashboard service is healthy"
    else
        log_warning "Dashboard service health check failed or not implemented"
    fi
    
    # Check if services are accessible
    sleep 5
    
    if curl -f http://localhost:8501/_stcore/health &> /dev/null; then
        log_success "Dashboard is accessible at http://localhost:8501"
    else
        log_warning "Dashboard may not be fully ready yet"
    fi
}

stop_services() {
    log_info "Stopping SCEG services..."
    
    cd "$PROJECT_ROOT"
    docker-compose down
    
    log_success "SCEG services stopped"
}

restart_services() {
    log_info "Restarting SCEG services..."
    
    cd "$PROJECT_ROOT"
    docker-compose restart
    
    log_success "SCEG services restarted"
}

show_status() {
    log_info "SCEG Service Status:"
    echo
    
    cd "$PROJECT_ROOT"
    docker-compose ps
    echo
    
    log_info "Service Logs (last 50 lines):"
    echo "=== Pipeline Service ==="
    docker-compose logs --tail=50 pipeline
    echo
    echo "=== Dashboard Service ==="
    docker-compose logs --tail=50 dashboard
}

show_usage() {
    echo "Usage: $0 [COMMAND]"
    echo
    echo "Commands:"
    echo "  deploy     Deploy SCEG system (build and start)"
    echo "  start      Start SCEG services"
    echo "  stop       Stop SCEG services"
    echo "  restart    Restart SCEG services"
    echo "  status     Show service status and logs"
    echo "  logs       Show service logs"
    echo "  clean      Clean up containers and volumes"
    echo "  build      Build Docker images only"
    echo "  help       Show this help message"
    echo
    echo "Examples:"
    echo "  $0 deploy     # Full deployment"
    echo "  $0 start      # Start existing deployment"
    echo "  $0 logs       # View logs"
}

show_logs() {
    log_info "Showing service logs..."
    
    cd "$PROJECT_ROOT"
    docker-compose logs -f
}

clean_up() {
    log_warning "This will remove all SCEG containers, networks, and volumes."
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "Cleaning up SCEG deployment..."
        
        cd "$PROJECT_ROOT"
        docker-compose down -v --remove-orphans
        
        # Remove unused images
        docker image prune -f
        
        log_success "SCEG deployment cleaned up"
    else
        log_info "Cleanup cancelled"
    fi
}

build_only() {
    log_info "Building Docker images only..."
    
    cd "$PROJECT_ROOT"
    docker-compose build
    
    if [ $? -eq 0 ]; then
        log_success "Docker images built successfully"
    else
        log_error "Failed to build Docker images"
        exit 1
    fi
}

# Main script logic
main() {
    case "${1:-deploy}" in
        "deploy")
            check_prerequisites
            create_env_file
            build_images
            start_services
            log_success "SCEG deployment completed successfully!"
            echo
            log_info "Access URLs:"
            echo "  Dashboard: http://localhost:8501"
            echo "  Pipeline:  http://localhost:8000"
            echo
            log_info "To view logs: $0 logs"
            log_info "To stop services: $0 stop"
            ;;
        "start")
            check_prerequisites
            start_services
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            restart_services
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs
            ;;
        "clean")
            clean_up
            ;;
        "build")
            check_prerequisites
            build_only
            ;;
        "help"|"-h"|"--help")
            show_usage
            ;;
        *)
            log_error "Unknown command: $1"
            show_usage
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"