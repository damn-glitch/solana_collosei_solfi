#!/bin/bash

# SolFi Lending Platform Deployment Script

set -e  # Exit on error

echo "🚀 SolFi Lending Platform Deployment Script"
echo "==========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    print_status "Python version $python_version is compatible"
else
    print_error "Python version $python_version is not compatible. Please install Python 3.8 or higher."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    print_status "Virtual environment created"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
print_status "Virtual environment activated"

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
print_status "pip upgraded"

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt > /dev/null 2>&1
print_status "Dependencies installed"

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    print_warning "Please edit .env file with your configuration"
else
    print_status ".env file exists"
fi

# Check Solana CLI (optional)
if command -v solana &> /dev/null; then
    solana_version=$(solana --version | cut -d' ' -f2)
    print_status "Solana CLI version $solana_version found"
else
    print_warning "Solana CLI not found (optional for smart contract deployment)"
fi

# Run configuration validation
echo "Validating configuration..."
python3 -c "import config; config.validate_config()" 2>/dev/null
if [ $? -eq 0 ]; then
    print_status "Configuration validated"
else
    print_warning "Configuration validation failed - using defaults"
fi

# Option to run in different modes
echo ""
echo "How would you like to run the application?"
echo "1) Development mode (with auto-reload)"
echo "2) Production mode"
echo "3) Just setup, don't run"
echo ""
read -p "Enter your choice (1-3): " choice

case $choice in
    1)
        echo "Starting in development mode..."
        streamlit run app.py \
            --server.runOnSave true \
            --server.fileWatcherType auto \
            --theme.base "light" \
            --theme.primaryColor "#667eea" \
            --server.address localhost \
            --server.port 8501
        ;;
    2)
        echo "Starting in production mode..."
        streamlit run app.py \
            --server.headless true \
            --server.address 0.0.0.0 \
            --server.port ${PORT:-8501} \
            --server.enableCORS false \
            --server.enableXsrfProtection true
        ;;
    3)
        print_status "Setup complete! Run 'streamlit run app.py' to start the application."
        ;;
    *)
        print_error "Invalid choice. Exiting."
        exit 1
        ;;
esac

echo ""
print_status "Deployment script completed!"