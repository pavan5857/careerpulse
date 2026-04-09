# CareerPulse: AI-Based Resume Evaluation and Learning Path Generator

## Overview
CareerPulse is a dual-interface AI system that helps recruiters rank resumes and helps candidates understand their skill gaps with personalized learning paths.

## Features

### For Recruiters
- Upload job descriptions
- Batch process multiple resumes (PDF/DOC)
- AI-powered resume ranking using Sentence-BERT
- View candidates ranked by match score
- Skills analysis for each candidate

### For Candidates
- Upload resume for analysis
- Get match percentage with job requirements
- See ranking among all applicants
- Identify missing skills
- Get personalized learning recommendations (YouTube/Coursera)

## Technology Stack
- **Backend**: Flask (Python)
- **AI/ML**: Sentence-BERT, scikit-learn
- **Document Processing**: PyPDF2, python-docx
- **Data Structures**: Max-Heap Priority Queue
- **Frontend**: HTML, CSS, JavaScript

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Quick Start
1. **Test the application**:
   ```bash
   python test_app.py
   ```
2. **Run demo** (optional):
   ```bash
   python demo.py
   ```
3. **Start the application**:
   ```bash
   # On Windows
   run.bat
   
   # On Mac/Linux
   pip install -r requirements.txt
   python app.py
   ```
4. **Open your browser** and go to `http://localhost:5000`

### Manual Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

## Usage Guide

### For Recruiters
1. Go to **Recruiter Dashboard**
2. **Upload Job Description** - Paste the job requirements
3. **Upload Resumes** - Select multiple PDF/DOC files
4. **View Rankings** - See candidates ranked by AI match score

### For Candidates
1. Go to **Candidate Dashboard**
2. **Upload Resume** - Select your PDF/DOC resume
3. **View Analysis**:
   - Match percentage with job requirements
   - Your rank among all candidates
   - Current skills identified
   - Missing skills to develop
   - Personalized learning path with course recommendations

## Project Structure
```
CareerPulse/
├── app.py                 # Main Flask application
├── resume_processor.py    # Resume parsing and AI matching
├── learning_path.py       # Learning recommendations engine
├── test_app.py           # Test script to verify setup
├── demo.py               # Demo script with sample data
├── requirements.txt       # Python dependencies
├── run.bat               # Windows setup script
├── sample_job_description.txt # Sample job posting
├── templates/            # HTML templates
│   ├── index.html        # Home page
│   ├── recruiter.html    # Recruiter dashboard
│   └── candidate.html    # Candidate dashboard
└── uploads/              # Temporary file storage
```

## AI Features

### Resume Matching Algorithm
1. **Text Extraction**: Extracts text from PDF/DOC files
2. **Embedding Generation**: Uses Sentence-BERT to create semantic embeddings
3. **Similarity Calculation**: Computes cosine similarity between resume and job description
4. **Ranking**: Uses Max-Heap to maintain sorted candidate list

### Skill Gap Analysis
1. **Skill Extraction**: Identifies technical skills using regex patterns
2. **Gap Identification**: Compares candidate skills with job requirements
3. **Priority Ranking**: Ranks missing skills by frequency in job description

### Learning Path Generation
1. **Skill Prioritization**: Orders skills by importance to the role
2. **Course Mapping**: Maps skills to curated YouTube and Coursera courses
3. **Personalized Recommendations**: Generates custom learning roadmap

## Supported File Formats
- **PDF**: .pdf files
- **Word Documents**: .docx files

## Supported Skills Detection
- Programming: Python, Java, JavaScript, React, Node.js
- Databases: SQL, MySQL
- Cloud: AWS
- DevOps: Docker, Kubernetes, Git
- Web: HTML, CSS
- Data Science: Machine Learning, AI, Data Science, Analytics
- Management: Project Management, Agile, Scrum

## Demo Data
The system includes sample course recommendations for common technical skills. In production, this would integrate with:
- YouTube Data API for real course data
- Coursera API for course information
- LinkedIn Learning API
- Udemy API

## Future Enhancements
- Real-time API integration for course data
- Advanced NLP for better skill extraction
- Resume parsing improvements
- User authentication and data persistence
- Advanced analytics and reporting
- Mobile-responsive design

## Troubleshooting

### Common Issues
1. **Import Errors**: Ensure all dependencies are installed via `pip install -r requirements.txt`
2. **File Upload Issues**: Check that uploads/ directory exists
3. **Model Download**: First run may take time to download Sentence-BERT model

### Performance Notes
- First run downloads the AI model (~80MB)
- Processing time depends on resume length and number of files
- Recommended: Process batches of 10-20 resumes at a time

## License
This project is for educational and demonstration purposes.