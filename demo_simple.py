#!/usr/bin/env python3
"""
CareerPulse Simple Demo Script
Works without heavy ML dependencies
"""

from resume_processor_simple import ResumeProcessor
from learning_path import LearningPathGenerator

def demo_resume_matching():
    """Demonstrate resume matching functionality"""
    print("Resume Matching Demo\n")
    
    # Sample job description
    job_description = """
    Software Developer - Full Stack Position
    
    Required Skills:
    - Python programming (3+ years)
    - JavaScript and React.js
    - SQL database management
    - Git version control
    - AWS cloud services
    - Machine Learning experience
    """
    
    # Sample resume texts
    resumes = {
        "John_Smith": "Experienced Python developer with 5 years in web development. Skilled in JavaScript, React, SQL, and Git. Built several web applications using AWS services.",
        "Jane_Doe": "Full-stack developer with expertise in Python, React, Node.js, and SQL. Experience with Docker, Kubernetes, and AWS cloud deployment. Machine Learning enthusiast.",
        "Bob_Wilson": "Junior developer with Python and HTML/CSS skills. Learning JavaScript and React. Familiar with Git version control."
    }
    
    processor = ResumeProcessor()
    learning_gen = LearningPathGenerator()
    
    print("Job Description:")
    print(job_description)
    print("\n" + "="*60 + "\n")
    
    # Process each resume
    candidates = []
    for name, resume_text in resumes.items():
        # Calculate similarity
        similarity = processor.calculate_similarity(resume_text, job_description)
        
        # Extract skills
        skills = processor.extract_skills(resume_text)
        missing_skills = processor.get_missing_skills(skills, job_description)
        
        candidate = {
            'name': name,
            'score': similarity,
            'skills': skills,
            'missing_skills': missing_skills
        }
        candidates.append(candidate)
        
        print(f"Candidate: {name}")
        print(f"Match Score: {similarity*100:.1f}%")
        print(f"Current Skills: {', '.join(skills) if skills else 'None detected'}")
        print(f"Missing Skills: {', '.join(missing_skills) if missing_skills else 'None'}")
        
        # Generate learning path for missing skills
        if missing_skills:
            learning_path = learning_gen.generate_learning_path(missing_skills[:3])  # Top 3
            print("Recommended Learning:")
            for item in learning_path:
                print(f"  - {item['skill'].title()}: {item['courses']['youtube'][0]}")
        
        print("\n" + "-"*40 + "\n")
    
    # Rank candidates
    ranked = sorted(candidates, key=lambda x: x['score'], reverse=True)
    print("Final Rankings:")
    for i, candidate in enumerate(ranked, 1):
        print(f"{i}. {candidate['name']} - {candidate['score']*100:.1f}%")

def demo_learning_paths():
    """Demonstrate learning path generation"""
    print("\nLearning Path Demo\n")
    
    learning_gen = LearningPathGenerator()
    
    # Sample missing skills
    missing_skills = ['docker', 'kubernetes', 'machine learning', 'aws']
    
    print(f"Missing Skills: {', '.join(missing_skills)}")
    print("\nGenerated Learning Path:")
    
    learning_path = learning_gen.generate_learning_path(missing_skills)
    
    for item in learning_path:
        print(f"\n{item['skill'].upper()}:")
        print(f"  YouTube: {', '.join(item['courses']['youtube'])}")
        print(f"  Coursera: {', '.join(item['courses']['coursera'])}")

def main():
    print("CareerPulse Simple Demo\n")
    print("This demo shows how CareerPulse matches resumes with job descriptions")
    print("and generates personalized learning paths.\n")
    0
    
    try:
        demo_resume_matching()
        demo_learning_paths()
        
        print("\nDemo completed successfully!")
        print("\nTo use the web interface:")
        print("1. Install remaining dependencies: pip install sentence-transformers")
        print("2. Run: python app.py")
        print("3. Open: http://localhost:5000")
        
    except Exception as e:
        print(f"Demo failed: {e}")
        print("Make sure dependencies are installed: pip install flask PyPDF2 python-docx scikit-learn")

if __name__ == "__main__":
    main()