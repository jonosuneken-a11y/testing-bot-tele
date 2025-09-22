#!/bin/bash

# WhatsApp Bot Deploy Script
# This script helps you deploy the bot to various platforms

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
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

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if git is initialized
check_git() {
    if [ ! -d ".git" ]; then
        print_info "Initializing git repository..."
        git init
        git add .
        git commit -m "Initial commit: WhatsApp Bot"
        print_success "Git repository initialized"
    fi
}

# Function to check required files
check_files() {
    required_files=("bot.py" "requirements.txt" ".env.example")
    for file in "${required_files[@]}"; do
        if [ ! -f "$file" ]; then
            print_error "Required file $file not found!"
            exit 1
        fi
    done
    print_success "All required files found"
}

# Function to setup environment
setup_env() {
    if [ ! -f ".env" ]; then
        print_info "Creating .env file from template..."
        cp .env.example .env
        print_warning "Please edit .env file with your configuration"
        print_info "Required variables:"
        echo "  BOT_TOKEN=your_telegram_bot_token_here"
        echo "  OTP_GROUP_ID=-1001234567890"
        echo ""
        read -p "Press Enter after editing .env file..."
    fi
}

# Function to encode Gmail credentials (optional)
setup_gmail_credentials() {
    if [ -f "gmail_credentials.json" ]; then
        print_info "Encoding Gmail credentials..."
        base64 -w 0 gmail_credentials.json > gmail_credentials.b64
        print_success "Gmail credentials encoded to gmail_credentials.b64"
        print_info "Add this to your environment variables:"
        echo "  GMAIL_CREDENTIALS_BASE64=$(cat gmail_credentials.b64)"
    else
        print_warning "gmail_credentials.json not found. Gmail API features will be disabled."
    fi
}

# Function to deploy to Railway.app
deploy_railway() {
    print_info "Deploying to Railway.app..."
    
    check_git
    check_files
    setup_env
    
    # Check if railway CLI is installed
    if ! command_exists railway; then
        print_error "Railway CLI not found. Please install it first:"
        echo "  npm install -g @railway/cli"
        exit 1
    fi
    
    # Login to Railway
    print_info "Logging in to Railway..."
    railway login || true
    
    # Initialize Railway project
    if [ ! -f "railway.json" ]; then
        print_info "Initializing Railway project..."
        railway init || true
    fi
    
    # Deploy
    print_info "Deploying to Railway..."
    railway up
    
    print_success "Deployed to Railway.app!"
    print_info "Check your Railway dashboard for status and logs"
}

# Function to deploy to Render.com
deploy_render() {
    print_info "Deploying to Render.com..."
    
    check_git
    check_files
    setup_env
    
    # Check if render CLI is installed
    if ! command_exists render; then
        print_error "Render CLI not found. Please install it first:"
        echo "  npm install -g @render/cli"
        exit 1
    fi
    
    # Login to Render
    print_info "Logging in to Render..."
    render login || true
    
    # Deploy
    print_info "Deploying to Render..."
    render deploy
    
    print_success "Deployed to Render.com!"
    print_info "Check your Render dashboard for status and logs"
}

# Function to deploy to Heroku
deploy_heroku() {
    print_info "Deploying to Heroku..."
    
    check_git
    check_files
    setup_env
    
    # Check if Heroku CLI is installed
    if ! command_exists heroku; then
        print_error "Heroku CLI not found. Please install it first:"
        echo "  Visit: https://devcenter.heroku.com/articles/heroku-cli"
        exit 1
    fi
    
    # Login to Heroku
    print_info "Logging in to Heroku..."
    heroku login || true
    
    # Create Heroku app
    app_name="whatsapp-bot-$(date +%s)"
    print_info "Creating Heroku app: $app_name"
    heroku create $app_name || true
    
    # Set buildpack
    heroku buildpacks:set heroku/python
    
    # Set environment variables
    print_info "Setting environment variables..."
    heroku config:set BOT_TOKEN=$(grep BOT_TOKEN .env | cut -d= -f2)
    heroku config:set OTP_GROUP_ID=$(grep OTP_GROUP_ID .env | cut -d= -f2)
    
    # Add Gmail credentials if available
    if [ -f "gmail_credentials.b64" ]; then
        heroku config:set GMAIL_CREDENTIALS_BASE64=$(cat gmail_credentials.b64)
    fi
    
    # Deploy
    print_info "Deploying to Heroku..."
    git push heroku main
    
    print_success "Deployed to Heroku!"
    print_info "App URL: $(heroku apps:info --json | grep -o '"web_url":"[^"]*' | cut -d'"' -f4)"
    print_warning "Remember to set up UptimeRobot to keep the bot alive!"
}

# Function to deploy to Vercel
deploy_vercel() {
    print_info "Deploying to Vercel..."
    
    check_git
    check_files
    setup_env
    
    # Check if Vercel CLI is installed
    if ! command_exists vercel; then
        print_error "Vercel CLI not found. Please install it first:"
        echo "  npm install -g vercel"
        exit 1
    fi
    
    # Create api directory for serverless function
    mkdir -p api
    
    # Create serverless function
    cat > api/vercel.py << 'EOF'
import json
import os
import sys
import threading
import time
from bot import WhatsAppBot

# Global bot instance
bot_instance = None
bot_thread = None

def start_bot():
    """Start the WhatsApp bot"""
    global bot_instance
    try:
        bot_instance = WhatsAppBot()
        bot_instance.run()
    except Exception as e:
        print(f"Error starting bot: {e}")

def handler(event, context):
    """Vercel serverless function handler"""
    global bot_thread
    
    # Start bot in background if not running
    if bot_thread is None or not bot_thread.is_alive():
        bot_thread = threading.Thread(target=start_bot, daemon=True)
        bot_thread.start()
        time.sleep(2)  # Give bot time to start
    
    # Return health status
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps({
            'status': 'running',
            'message': 'WhatsApp bot is running in background'
        })
    }
EOF
    
    # Deploy
    print_info "Deploying to Vercel..."
    vercel --prod
    
    print_success "Deployed to Vercel!"
    print_info "Remember to set up external monitoring to keep the bot alive!"
}

# Function to create GitHub repository
create_github_repo() {
    print_info "Setting up GitHub repository..."
    
    check_git
    check_files
    
    # Check if GitHub CLI is installed
    if ! command_exists gh; then
        print_error "GitHub CLI not found. Please install it first:"
        echo "  Visit: https://cli.github.com/"
        exit 1
    fi
    
    # Login to GitHub
    print_info "Logging in to GitHub..."
    gh auth login || true
    
    # Create repository
    repo_name="whatsapp-bot-$(date +%s)"
    print_info "Creating GitHub repository: $repo_name"
    gh repo create $repo_name --public --source=. --remote=origin --push
    
    print_success "GitHub repository created!"
    print_info "Repository URL: $(gh repo view --json url -q .url)"
}

# Function to show help
show_help() {
    echo "WhatsApp Bot Deploy Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  railway     Deploy to Railway.app (recommended)"
    echo "  render      Deploy to Render.com"
    echo "  heroku      Deploy to Heroku"
    echo "  vercel      Deploy to Vercel"
    echo "  github      Create GitHub repository"
    echo "  setup       Setup environment and check files"
    echo "  help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 railway"
    echo "  $0 setup"
    echo "  $0 github"
    echo ""
    echo "Prerequisites:"
    echo "  - Python 3.8+"
    echo "  - Git"
    echo "  - Platform-specific CLI (railway, heroku, etc.)"
    echo "  - Telegram bot token"
    echo "  - GitHub account (for most platforms)"
}

# Main script logic
main() {
    case "${1:-}" in
        "railway")
            deploy_railway
            ;;
        "render")
            deploy_render
            ;;
        "heroku")
            deploy_heroku
            ;;
        "vercel")
            deploy_vercel
            ;;
        "github")
            create_github_repo
            ;;
        "setup")
            check_files
            setup_env
            setup_gmail_credentials
            print_success "Setup complete!"
            ;;
        "help"|"-h"|"--help")
            show_help
            ;;
        "")
            print_error "No command specified. Use 'help' to see available commands."
            exit 1
            ;;
        *)
            print_error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main function
main "$@"