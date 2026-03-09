#!/bin/bash

# SCEG Local Development Script
# Sets up and runs SCEG locally for development and testing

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
VENV_DIR="$PROJECT_ROOT/.venv"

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

check_python() {
    log_info "Checking Python installation..."
    
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is not installed. Please install Python 3.8 or higher."
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
    log_success "Python $PYTHON_VERSION is available"
}

setup_virtual_environment() {
    log_info "Setting up virtual environment..."
    
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
        log_success "Virtual environment created at $VENV_DIR"
    else
        log_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip
    python -m pip install --upgrade pip
    
    log_success "Virtual environment activated and pip upgraded"
}

install_dependencies() {
    log_info "Installing dependencies..."
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Install requirements
    pip install -r "$PROJECT_ROOT/requirements.txt"
    
    log_success "Dependencies installed successfully"
}

run_tests() {
    log_info "Running tests..."
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Run tests
    cd "$PROJECT_ROOT"
    python -m pytest tests/ -v
    
    if [ $? -eq 0 ]; then
        log_success "All tests passed"
    else
        log_error "Some tests failed"
        exit 1
    fi
}

run_pipeline() {
    log_info "Starting SCEG pipeline..."
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Run pipeline
    cd "$PROJECT_ROOT"
    python main.py --demo --mode random
    
    log_success "Pipeline started"
}

run_dashboard() {
    log_info "Starting SCEG dashboard..."
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Run dashboard
    cd "$PROJECT_ROOT"
    streamlit run dashboard/app.py --server.port 8501 --server.headless true
    
    log_success "Dashboard started at http://localhost:8501"
}

run_full_system() {
    log_info "Starting full SCEG system..."
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Start pipeline in background
    cd "$PROJECT_ROOT"
    python main.py --demo --mode random &
    PIPELINE_PID=$!
    
    log_info "Pipeline started with PID $PIPELINE_PID"
    
    # Wait for pipeline to start
    sleep 5
    
    # Start dashboard
    streamlit run dashboard/app.py --server.port 8501 --server.headless true &
    DASHBOARD_PID=$!
    
    log_info "Dashboard started with PID $DASHBOARD_PID"
    
    log_success "Full SCEG system started"
    log_info "Access URLs:"
    echo "  Dashboard: http://localhost:8501"
    echo "  Pipeline:  http://localhost:8000"
    echo
    log_info "To stop the system, press Ctrl+C or run: $0 stop"
    
    # Wait for user to stop
    wait
}

stop_system() {
    log_info "Stopping SCEG system..."
    
    # Kill background processes
    pkill -f "python main.py" || true
    pkill -f "streamlit run" || true
    
    log_success "SCEG system stopped"
}

show_usage() {
    echo "Usage: $0 [COMMAND]"
    echo
    echo "Commands:"
    echo "  setup      Set up local development environment"
    echo "  install    Install dependencies only"
    echo "  test       Run tests"
    echo "  pipeline   Start pipeline only"
    echo "  dashboard  Start dashboard only"
    echo "  run        Start full system"
    echo "  stop       Stop running services"
    echo "  clean      Clean up virtual environment"
    echo "  help       Show this help message"
    echo
    echo "Examples:"
    echo "  $0 setup    # Initial setup"
    echo "  $0 run      # Start full system"
    echo "  $0 test     # Run tests"
}

setup_environment() {
    log_info "Setting up SCEG local development environment..."
    
    check_python
    setup_virtual_environment
    install_dependencies
    
    # Create necessary directories
    mkdir -p "$PROJECT_ROOT/data"
    mkdir -p "$PROJECT_ROOT/logs"
    mkdir -p "$PROJECT_ROOT/docs/knowledge"
    
    # Create sample environment file if it doesn't exist
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        cat > "$PROJECT_ROOT/.env" << EOF
# SCEG Local Development Environment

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
        log_success "Created .env file"
    fi
    
    log_success "Local development environment setup completed!"
    echo
    log_info "Next steps:"
    echo "  1. Activate virtual environment: source $VENV_DIR/bin/activate"
    echo "  2. Run tests: $0 test"
    echo "  3. Start system: $0 run"
}

clean_environment() {
    log_warning "This will remove the virtual environment and all installed packages."
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "Cleaning up local development environment..."
        
        # Stop any running services
        stop_system
        
        # Remove virtual environment
        rm -rf "$VENV_DIR"
        
        log_success "Local development environment cleaned up"
    else
        log_info "Cleanup cancelled"
    fi
}

# Main script logic
main() {
    case "${1:-help}" in
        "setup")
            setup_environment
            ;;
        "install")
            check_python
            setup_virtual_environment
            install_dependencies
            ;;
        "test")
            check_python
            setup_virtual_environment
            run_tests
            ;;
        "pipeline")
            check_python
            setup_virtual_environment
            run_pipeline
            ;;
        "dashboard")
            check_python
            setup_virtual_environment
            run_dashboard
            ;;
        "run")
            check_python
            setup_virtual_environment
            run_full_system
            ;;
        "stop")
            stop_system
            ;;
        "clean")
            clean_environment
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