#!/usr/bin/env python3
"""
Advanced Student Management System - Easy Startup Script
For Teachers and Administrators
"""

import os
import sys
import subprocess
import webbrowser
import time

def print_banner():
    """Print a professional startup banner"""
    print("\n" + "="*70)
    print("ADVANCED STUDENT MANAGEMENT SYSTEM")
    print("="*70)
    print("Professional Educational Platform")
    print("AI-Powered Features")
    print("Mobile-Friendly Design")
    print("Enterprise Security")
    print("="*70)

def check_dependencies():
    """Check if required dependencies are installed"""
    print("Checking system requirements...")
    
    required_packages = ['flask', 'flask_pymongo', 'werkzeug']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"[OK] {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"[MISSING] {package}")
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        
        for package in missing_packages:
            try:
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
                print(f"[INSTALLED] {package}")
            except subprocess.CalledProcessError:
                print(f"[FAILED] {package}")
                return False
    
    print("[READY] All dependencies ready!")
    return True

def check_mongodb():
    """Check if MongoDB is running"""
    print("Checking MongoDB connection...")
    
    try:
        import pymongo
        client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        client.server_info()
        print("[OK] MongoDB is running")
        return True
    except Exception as e:
        print("[ERROR] MongoDB is not running")
        print("Please start MongoDB first:")
        print("   Windows: Run 'mongod' in Command Prompt")
        print("   Mac/Linux: Run 'sudo systemctl start mongod'")
        return False

def start_application():
    """Start the Flask application"""
    print("\nStarting Advanced Student Management System...")
    print("="*70)
    print("SYSTEM INFORMATION:")
    print("URL: http://localhost:5000")
    print("For Teachers: Register and login to access all features")
    print("For Students: Login with teacher-provided credentials")
    print("Mobile: Access from any device - install as PWA")
    print("="*70)
    print("Starting server... (Press Ctrl+C to stop)")
    print("="*70)
    
    # Wait a moment then open browser
    time.sleep(2)
    try:
        webbrowser.open('http://localhost:5000')
        print("Opening browser automatically...")
    except:
        print("Please manually open: http://localhost:5000")
    
    # Start the application
    try:
        import app
        print("\n[SUCCESS] System started successfully!")
        print("Your Advanced Student Management System is now live!")
    except Exception as e:
        print(f"[ERROR] Error starting system: {e}")
        return False
    
    return True

def main():
    """Main startup function"""
    print_banner()
    
    # Check system requirements
    if not check_dependencies():
        print("[ERROR] System requirements not met. Please install missing packages.")
        return
    
    # Check MongoDB
    if not check_mongodb():
        print("[ERROR] MongoDB is required but not running.")
        print("Please start MongoDB and try again.")
        return
    
    # Start the application
    if start_application():
        print("\n[SUCCESS] Your system is ready!")
        print("Teachers can now register and start managing students!")
    else:
        print("\n[ERROR] Failed to start the system.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSystem stopped by user.")
        print("Thank you for using Advanced Student Management System!")
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        print("Please check your system configuration.")
