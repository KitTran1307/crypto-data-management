#!/bin/bash
# Crypto Data Management System - Linux/macOS Build Script
# This script creates a standalone executable using PyInstaller

echo "================================================"
echo "Building Crypto Data Management System"
echo "================================================"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed or not in PATH"
    echo "Please install Python 3.8+ and try again"
    exit 1
fi

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Found Python version: $python_version"

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/upgrade required packages
echo "Installing build dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf dist build *.spec

# Determine platform
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    PLATFORM="macOS"
    EXE_NAME="CryptoDataManager"
    ICON_OPTION="--icon=assets/icon.icns"
else
    # Linux
    PLATFORM="Linux"
    EXE_NAME="CryptoDataManager"
    ICON_OPTION=""
fi

echo "Building for $PLATFORM..."

# Create executable
echo "Building executable..."
pyinstaller --onefile \
    --windowed \
    --name "$EXE_NAME" \
    $ICON_OPTION \
    --add-data "src:src" \
    --add-data "README.md:." \
    --add-data "LICENSE:." \
    --hidden-import PySide6.QtCore \
    --hidden-import PySide6.QtGui \
    --hidden-import PySide6.QtWidgets \
    --hidden-import sqlite3 \
    --hidden-import openpyxl \
    --hidden-import pandas \
    --hidden-import requests \
    --hidden-import json \
    --hidden-import datetime \
    --hidden-import threading \
    --hidden-import queue \
    --hidden-import logging \
    --hidden-import configparser \
    --hidden-import fuzzywuzzy \
    --hidden-import schedule \
    --paths src \
    main.py

if [ $? -ne 0 ]; then
    echo "ERROR: Build failed!"
    exit 1
fi

# Create distribution folder
echo "Creating distribution package..."
mkdir -p release
cp "dist/$EXE_NAME" release/
cp README.md release/
cp LICENSE release/
cp requirements.txt release/

# Create sample configuration
echo "Creating sample configuration..."
mkdir -p release/config
cat > release/config/sample_config.json << EOF
{
  "api": {
    "priority_order": ["Bybit", "Binance", "Kraken"],
    "timeout_seconds": 30,
    "retry_attempts": 3
  },
  "data_fetching": {
    "default_interval": "1h",
    "default_period_days": 365,
    "default_storage_format": "sqlite"
  },
  "storage": {
    "data_directory": "data",
    "compress_csv": true,
    "compression_threshold_mb": 1.0
  }
}
EOF

# Create startup script
echo "Creating startup script..."
cat > release/start.sh << 'EOF'
#!/bin/bash
echo "Starting Crypto Data Management System..."
./CryptoDataManager
EOF

# Make scripts executable
chmod +x release/CryptoDataManager
chmod +x release/start.sh

# Create installer for macOS
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Creating macOS app bundle..."
    mkdir -p "release/CryptoDataManager.app/Contents/MacOS"
    mkdir -p "release/CryptoDataManager.app/Contents/Resources"
    
    # Move executable to app bundle
    mv "release/CryptoDataManager" "release/CryptoDataManager.app/Contents/MacOS/"
    
    # Create Info.plist
    cat > "release/CryptoDataManager.app/Contents/Info.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>CryptoDataManager</string>
    <key>CFBundleIdentifier</key>
    <string>com.cryptodatamanagement.app</string>
    <key>CFBundleName</key>
    <string>Crypto Data Management</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.15</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF
fi

echo "================================================"
echo "Build completed successfully!"
echo "================================================"
echo ""
echo "Distribution files created in 'release' folder:"
if [[ "$OSTYPE" == "darwin"* ]]; then
echo "- CryptoDataManager.app (macOS application bundle)"
else
echo "- CryptoDataManager (Linux executable)"
fi
echo "- README.md (Documentation)"
echo "- LICENSE (MIT License)"
echo "- requirements.txt (Dependencies list)"
echo "- config/sample_config.json (Sample configuration)"
echo "- start.sh (Startup script)"
echo ""
echo "You can now distribute the 'release' folder to users."
echo "The executable is standalone and doesn't require Python installation."
echo ""

# Create archive
echo "Creating distribution archive..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    cd release && zip -r "../CryptoDataManager-macOS.zip" . && cd ..
    echo "Archive created: CryptoDataManager-macOS.zip"
else
    cd release && tar -czf "../CryptoDataManager-Linux.tar.gz" . && cd ..
    echo "Archive created: CryptoDataManager-Linux.tar.gz"
fi

echo "Build process completed!"