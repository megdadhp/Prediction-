#!/bin/bash
# Network Traffic Prediction - Run Script
# سكربت تشغيل المشروع

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "${BLUE}============================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}============================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"ww

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Check if running as root for Mininet
check_root() {
    if [ "$EUID" -ne 0 ] && [ "$1" = "mininet" ]; then
        print_error "يرجى تشغيل سكربت Mininet بصلاحيات root"
        echo "استخدم: sudo ./run.sh mininet"
        exit 1
    fi
}

# Setup environment
setup() {
    print_header "إعداد البيئة"
    
    # Create directories
    mkdir -p data models logs
    
    # Check Python version
    python_version=$(python3 --version 2>&1 | awk '{print $2}')
    print_success "Python version: $python_version"
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        print_warning "إنشاء بيئة افتراضية..."
        python3 -m venv venv
    fi
     zz
    # Activate virtual environment
    source venv/bin/activate
    
    # Install requirements
    if [ ! -f "venv/.installed" ]; then
        print_warning "تثبيت المتطلبات..."
        pip install -q -r requirements.txt
        touch venv/.installed
        print_success "تم تثبيت المتطلبات"
    fi
    
    # Copy .env if not exists
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_warning "تم إنشاء ملف .env من .env.example"
        fi
    fi
}

# Train model
train() {
    print_header "تدريب نموذج LSTM"
    source venv/bin/activate
    
    # Check if data exists
    if [ ! -f "data/network_traffic.csv" ]; then
        print_warning "إنشاء بيانات تجريبية..."
        python train_lstm.py --data data/network_traffic.csv --epochs 1
    fi
    
    print_warning "بدء التدريب..."
    python train_lstm.py \
        --data data/network_traffic.csv \
        --epochs 50 \
        --hidden-dim 128 \
        --num-layers 2 \
        --plot
    
    print_success "اكتمل التدريب"
}

# Run Mininet simulation
run_mininet() {
    print_header "تشغيل محاكاة Mininet"
    check_root "mininet"
    
    source venv/bin/activate
    
    print_warning "تشغيل Mininet مع طوبولوجيا شجرة..."
    python mininet_simulation.py \
        --topology tree \
        --switches 7 \
        --hosts 8 \
        --generate-traffic \
        --intensity medium \
        --duration 300 &
    
    MININET_PID=$!
    print_success "Mininet يعمل (PID: $MININET_PID)"
    
    # Wait for Mininet to start
    sleep 5
}

# Run Flask application
run_flask() {
    print_header "تشغيل تطبيق Flask"
    source venv/bin/activate
    
    print_warning "تشغيل الخادم على http://localhost:5000"
    print_warning "اضغط Ctrl+C للإيقاف"
    
    python app.py
}

# Run tests
run_tests() {
    print_header "تشغيل الاختبارات"
    source venv/bin/activate
    
    pytest tests/ -v --tb=short
}

# Run all components
run_all() {
    print_header "تشغيل جميع المكونات"
    
    # Setup
    setup
    
    # Train if model doesn't exist
    if [ ! -f "models/lstm_model.pth" ]; then
        train
    fi
    
    # Run Mininet in background (if root)
    if [ "$EUID" -eq 0 ]; then
        run_mininet
    else
        print_warning "تخطي Mininet (يتطلب root)"
    fi
    
    # Run Flask
    run_flask
}

# Show help
show_help() {
    echo "Network Traffic Prediction - Run Script"
    echo ""
    echo "Usage: ./run.sh [command]"
    echo ""
    echo "Commands:"
    echo "  setup     إعداد البيئة"
    echo "  train     تدريب النموذج"
    echo "  mininet   تشغيل محاكاة Mininet (يتطلب root)"
    echo "  flask     تشغيل تطبيق Flask"
    echo "  test      تشغيل الاختبارات"
    echo "  all       تشغيل جميع المكونات"
    echo "  help      عرض هذه المساعدة"
    echo ""
    echo "Examples:"
    echo "  ./run.sh setup"
    echo "  ./run.sh train"
    echo "  sudo ./run.sh mininet"
    echo "  ./run.sh flask"
    echo "  ./run.sh all"
}

# Main
main() {
    case "${1:-all}" in
        setup)
            setup
            ;;
        train)
            setup
            train
            ;;
        mininet)
            check_root "mininet"
            setup
            run_mininet
            ;;
        flask)
            setup
            run_flask
            ;;
        test)
            setup
            run_tests
            ;;
        all)
            run_all
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "أمر غير معروف: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main
main "$@"
