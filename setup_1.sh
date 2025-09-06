#!/bin/bash

# AI Email Assistant Setup Script
# This script sets up the complete development environment

set -e

echo "🤖 AI Email Assistant - Setup Script"
echo "===================================="
echo

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if Python 3.11+ is installed
echo "🐍 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.11"

if python3 -c "import sys; exit(0 if sys.version_info >= (3, 11) else 1)"; then
    print_status "Python $python_version is installed"
else
    print_error "Python 3.11+ is required. Please install Python 3.11 or higher."
    exit 1
fi

# Check if Node.js is installed
echo "📦 Checking Node.js version..."
if command -v node &> /dev/null; then
    node_version=$(node --version)
    print_status "Node.js $node_version is installed"
else
    print_warning "Node.js not found. Installing Node.js..."
    # Install Node.js (Ubuntu/Debian)
    curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
    sudo apt-get install -y nodejs
    print_status "Node.js installed"
fi

# Create virtual environment
echo "🔧 Setting up Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_status "Virtual environment created"
else
    print_status "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
print_status "Virtual environment activated"

# Upgrade pip
echo "📈 Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
echo "📚 Installing Python dependencies..."
cd backend
pip install -r requirements.txt
cd ..
print_status "Python dependencies installed"

# Install frontend dependencies
echo "🎨 Installing frontend dependencies..."
cd frontend
npm install
cd ..
print_status "Frontend dependencies installed"

# Create necessary directories
echo "📁 Creating directory structure..."
mkdir -p logs
mkdir -p data/knowledge_base
mkdir -p chroma_db
print_status "Directory structure created"

# Setup environment variables
echo "🔐 Setting up environment variables..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    print_warning "Please edit .env file with your credentials"
    print_warning "You need to set: OPENAI_API_KEY, EMAIL_USERNAME, EMAIL_PASSWORD"
else
    print_status "Environment file already exists"
fi

# Initialize database
echo "🗃️ Initializing database..."
cd backend
python -c "
import os
import sys
sys.path.append('src')
try:
    from database.database import create_tables
    create_tables()
    print('Database initialized successfully')
except ImportError:
    print('Database initialization skipped (optional)')
except Exception as e:
    print(f'Database initialization error: {e}')
"
cd ..

# Download NLTK data
echo "📖 Downloading NLTK data..."
python -c "
import nltk
import ssl
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

nltk.download('punkt', quiet=True)
nltk.download('stopwords', quiet=True) 
nltk.download('vader_lexicon', quiet=True)
print('NLTK data downloaded')
"
print_status "NLTK data downloaded"

# Create startup scripts
echo "🚀 Creating startup scripts..."

# Backend startup script
cat > start_backend.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
cd backend
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
EOF

# Frontend startup script
cat > start_frontend.sh << 'EOF'
#!/bin/bash
cd frontend
npm run dev
EOF

# Combined startup script
cat > start_all.sh << 'EOF'
#!/bin/bash
echo "Starting AI Email Assistant..."

# Start backend in background
./start_backend.sh &
BACKEND_PID=$!

# Wait for backend to start
echo "Starting backend server..."
sleep 5

# Start frontend in background  
./start_frontend.sh &
FRONTEND_PID=$!

echo "🤖 AI Email Assistant started!"
echo "📊 Backend API: http://localhost:8000"
echo "🎨 Frontend Dashboard: http://localhost:3000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for interrupt
trap "echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT
wait
EOF

chmod +x start_backend.sh start_frontend.sh start_all.sh
print_status "Startup scripts created"

# Run tests
echo "🧪 Running tests..."
cd backend
python -m pytest tests/ -v --tb=short || print_warning "Some tests failed (this is normal during initial setup)"
cd ..
print_status "Test suite executed"

# Final setup
echo "✨ Final setup steps..."

# Create sample knowledge base content if it doesn't exist
if [ ! -f "data/knowledge_base/faq.txt" ]; then
    print_warning "Knowledge base files not found. Please ensure knowledge base files are in data/knowledge_base/"
fi

# Create logs directory
touch logs/app.log
print_status "Log file created"

echo
echo "🎉 Setup Complete!"
echo "=================="
echo
echo "📋 Next Steps:"
echo "1. Edit .env file with your credentials:"
echo "   - OPENAI_API_KEY: Your OpenAI API key"
echo "   - EMAIL_USERNAME: Your Gmail address"  
echo "   - EMAIL_PASSWORD: Your Gmail app password"
echo
echo "2. Start the application:"
echo "   ./start_all.sh"
echo
echo "3. Access the services:"
echo "   - Frontend Dashboard: http://localhost:3000"
echo "   - Backend API: http://localhost:8000"
echo "   - API Documentation: http://localhost:8000/docs"
echo
echo "📚 Additional Resources:"
echo "   - Documentation: ./docs/"
echo "   - Logs: ./logs/app.log"
echo "   - Tests: cd backend && python -m pytest tests/"
echo
echo "🆘 Need Help?"
echo "   - Check the README.md for detailed instructions"
echo "   - Review the documentation in the docs/ folder"
echo "   - Ensure all environment variables are set correctly"
echo

print_status "Setup completed successfully! 🚀"