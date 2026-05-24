#!/bin/bash

# Advanced Student Management System - Deployment Script
# This script automates the deployment process for production environments

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="student-management-system"
DOCKER_COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"

# Functions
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

# Check if running as root
check_root() {
    if [[ $EUID -eq 0 ]]; then
        print_error "This script should not be run as root"
        exit 1
    fi
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if .env file exists
    if [ ! -f "$ENV_FILE" ]; then
        print_warning ".env file not found. Creating from env.example..."
        if [ -f "env.example" ]; then
            cp env.example .env
            print_warning "Please edit .env file with your configuration before continuing."
            read -p "Press Enter after editing .env file..."
        else
            print_error "env.example file not found. Please create .env file manually."
            exit 1
        fi
    fi
    
    print_success "Prerequisites check completed"
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p static/uploads
    mkdir -p logs
    mkdir -p ssl
    mkdir -p data/mongo
    mkdir -p data/redis
    
    print_success "Directories created"
}

# Generate SSL certificates (self-signed for development)
generate_ssl_certificates() {
    print_status "Generating SSL certificates..."
    
    if [ ! -f "ssl/cert.pem" ] || [ ! -f "ssl/key.pem" ]; then
        openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
        print_success "SSL certificates generated"
    else
        print_status "SSL certificates already exist"
    fi
}

# Build Docker images
build_images() {
    print_status "Building Docker images..."
    
    docker-compose -f $DOCKER_COMPOSE_FILE build --no-cache
    
    print_success "Docker images built successfully"
}

# Start services
start_services() {
    print_status "Starting services..."
    
    docker-compose -f $DOCKER_COMPOSE_FILE up -d
    
    print_success "Services started successfully"
}

# Wait for services to be ready
wait_for_services() {
    print_status "Waiting for services to be ready..."
    
    # Wait for MongoDB
    print_status "Waiting for MongoDB..."
    timeout=60
    while ! docker-compose -f $DOCKER_COMPOSE_FILE exec mongo mongosh --eval "db.runCommand('ping')" &> /dev/null; do
        sleep 2
        timeout=$((timeout - 2))
        if [ $timeout -le 0 ]; then
            print_error "MongoDB failed to start within 60 seconds"
            exit 1
        fi
    done
    print_success "MongoDB is ready"
    
    # Wait for Redis
    print_status "Waiting for Redis..."
    timeout=30
    while ! docker-compose -f $DOCKER_COMPOSE_FILE exec redis redis-cli ping &> /dev/null; do
        sleep 2
        timeout=$((timeout - 2))
        if [ $timeout -le 0 ]; then
            print_error "Redis failed to start within 30 seconds"
            exit 1
        fi
    done
    print_success "Redis is ready"
    
    # Wait for Flask app
    print_status "Waiting for Flask application..."
    timeout=60
    while ! curl -f http://localhost:5000/health &> /dev/null; do
        sleep 3
        timeout=$((timeout - 3))
        if [ $timeout -le 0 ]; then
            print_error "Flask application failed to start within 60 seconds"
            exit 1
        fi
    done
    print_success "Flask application is ready"
}

# Initialize database
initialize_database() {
    print_status "Initializing database..."
    
    # Create indexes
    docker-compose -f $DOCKER_COMPOSE_FILE exec mongo mongosh student_management_advanced --eval "
        db.users.createIndex({username: 1}, {unique: true});
        db.users.createIndex({email: 1}, {unique: true});
        db.courses.createIndex({name: 1, teacher: 1});
        db.assignments.createIndex({course: 1, teacher: 1});
        db.grades.createIndex({student: 1, assignment_id: 1});
        db.attendance.createIndex({student: 1, course: 1, date: 1});
        print('Database indexes created successfully');
    "
    
    print_success "Database initialized"
}

# Run health checks
run_health_checks() {
    print_status "Running health checks..."
    
    # Check if all services are running
    if docker-compose -f $DOCKER_COMPOSE_FILE ps | grep -q "Up"; then
        print_success "All services are running"
    else
        print_error "Some services are not running"
        docker-compose -f $DOCKER_COMPOSE_FILE ps
        exit 1
    fi
    
    # Check application health
    if curl -f http://localhost:5000/health &> /dev/null; then
        print_success "Application health check passed"
    else
        print_error "Application health check failed"
        exit 1
    fi
}

# Show deployment information
show_deployment_info() {
    print_success "Deployment completed successfully!"
    echo ""
    echo "🌐 Application URLs:"
    echo "   Main Application: http://localhost:5000"
    echo "   HTTPS (Nginx):    https://localhost"
    echo "   Monitoring:       http://localhost:3000 (Grafana)"
    echo "   Metrics:          http://localhost:9090 (Prometheus)"
    echo ""
    echo "📊 Default Credentials:"
    echo "   Grafana:          admin / admin123"
    echo "   MongoDB:          admin / password123"
    echo ""
    echo "🔧 Management Commands:"
    echo "   View logs:        docker-compose logs -f"
    echo "   Stop services:    docker-compose down"
    echo "   Restart services: docker-compose restart"
    echo "   Update app:       docker-compose pull && docker-compose up -d"
    echo ""
    echo "📁 Important Files:"
    echo "   Configuration:    .env"
    echo "   Logs:            ./logs/"
    echo "   Uploads:         ./static/uploads/"
    echo ""
}

# Cleanup function
cleanup() {
    print_status "Cleaning up..."
    docker-compose -f $DOCKER_COMPOSE_FILE down
    print_success "Cleanup completed"
}

# Main deployment function
main() {
    echo "🚀 Advanced Student Management System - Deployment Script"
    echo "=================================================="
    echo ""
    
    # Set up signal handlers
    trap cleanup EXIT
    
    # Run deployment steps
    check_root
    check_prerequisites
    create_directories
    generate_ssl_certificates
    build_images
    start_services
    wait_for_services
    initialize_database
    run_health_checks
    show_deployment_info
    
    print_success "Deployment completed successfully! 🎉"
}

# Handle command line arguments
case "${1:-}" in
    "start")
        start_services
        ;;
    "stop")
        docker-compose -f $DOCKER_COMPOSE_FILE down
        ;;
    "restart")
        docker-compose -f $DOCKER_COMPOSE_FILE restart
        ;;
    "logs")
        docker-compose -f $DOCKER_COMPOSE_FILE logs -f
        ;;
    "status")
        docker-compose -f $DOCKER_COMPOSE_FILE ps
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        main
        ;;
esac
