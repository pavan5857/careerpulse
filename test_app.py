#!/usr/bin/env python3
"""
Simple test script for CareerPulse application
"""

import os
import sys
from resume_processor import ResumeProcessor
from learning_path import LearningPathGenerator

def test_basic_functionality():
    """Test core functionality without files"""
    print("🧪 Testing CareerPulse Core Functionality...")
    
    # Test ResumeProcessor initialization
    try:
        processor = ResumeProcessor()
        print("✅ ResumeProcessor initialized successfully")
    except Exception as e:
        print(f"❌ ResumeProcessor initialization failed: {e}")
        return False
    
    # Test LearningPathGenerator
    try:
        learning_gen = LearningPathGenerator()
        print("✅ LearningPathGenerator initialized successfully")
    except Exception as e:
        print(f"❌ LearningPathGenerator initialization failed: {e}")
        return False
    
    # Test skill extraction
    sample_text = "I have experience with Python, JavaScript, React, SQL, and AWS cloud services."
    skills = processor.extract_skills(sample_text)
    print(f"✅ Skills extracted: {skills}")
    
    # Test learning path generation
    missing_skills = ['docker', 'kubernetes']
    learning_path = learning_gen.generate_learning_path(missing_skills)
    print(f"✅ Learning path generated for {len(learning_path)} skills")
    
    # Test similarity calculation
    job_desc = "We need a Python developer with React experience"
    resume_text = "I am a Python developer with 3 years of React experience"
    similarity = processor.calculate_similarity(resume_text, job_desc)
    print(f"✅ Similarity calculated: {similarity:.2f}")
    
    return True

def check_dependencies():
    """Check if all required packages are installed"""
    print("📦 Checking Dependencies...")
    
    required_packages = [
        'flask', 'sentence_transformers', 'PyPDF2', 
        'python-docx', 'numpy', 'scikit-learn'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    return True

def main():
    print("🚀 CareerPulse Application Test\n")
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    print()
    
    # Test basic functionality
    if not test_basic_functionality():
        sys.exit(1)
    
    print("\n🎉 All tests passed! CareerPulse is ready to use.")
    print("\nTo start the application:")
    print("1. Run: python app.py")
    print("2. Open: http://localhost:5000")

if __name__ == "__main__":
    main()