import os
import requests
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY')
YOUTUBE_SEARCH_URL = 'https://www.googleapis.com/youtube/v3/search'

class LearningPathGenerator:
    def __init__(self):
        self.fallback_youtube = {
            'python':             [{'title': 'Python Full Course for Beginners', 'url': 'https://www.youtube.com/watch?v=_uQrJ0TkZlc'}, {'title': 'Python for Everybody', 'url': 'https://www.youtube.com/watch?v=8DvywoWv6fI'}],
            'java':               [{'title': 'Java Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=eIrMbAQSU34'}, {'title': 'Java Full Course', 'url': 'https://www.youtube.com/watch?v=Qgl81fPcLc8'}],
            'javascript':         [{'title': 'JavaScript Crash Course', 'url': 'https://www.youtube.com/watch?v=hdI2bqOjy3c'}, {'title': 'Modern JavaScript Tutorial', 'url': 'https://www.youtube.com/watch?v=W6NZfCO5SIk'}],
            'react':              [{'title': 'React JS Crash Course', 'url': 'https://www.youtube.com/watch?v=w7ejDZ8SWv8'}, {'title': 'React Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=SqcY0GlETPk'}],
            'sql':                [{'title': 'SQL Tutorial - Full Database Course', 'url': 'https://www.youtube.com/watch?v=HXV3zeQKqGY'}, {'title': 'MySQL Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=7S_tz1z_5bA'}],
            'aws':                [{'title': 'AWS Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=k1RI5locZE4'}, {'title': 'AWS Certified Solutions Architect', 'url': 'https://www.youtube.com/watch?v=Ia-UEYYR44s'}],
            'machine learning':   [{'title': 'Machine Learning Course - CS229 Stanford', 'url': 'https://www.youtube.com/watch?v=jGwO_UgTS7I'}, {'title': 'Machine Learning Explained', 'url': 'https://www.youtube.com/watch?v=ukzFI9rgwfU'}],
            'data science':       [{'title': 'Data Science Full Course', 'url': 'https://www.youtube.com/watch?v=ua-CiDNNj30'}, {'title': 'Python for Data Science', 'url': 'https://www.youtube.com/watch?v=LHBE6Q9XlzI'}],
            'node':               [{'title': 'Node.js Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=TlB_eWDSMt4'}, {'title': 'Node.js Crash Course', 'url': 'https://www.youtube.com/watch?v=fBNz5xF-Kx4'}],
            'docker':             [{'title': 'Docker Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=fqMOX6JJhGo'}, {'title': 'Docker Crash Course', 'url': 'https://www.youtube.com/watch?v=pg19Z8LL06w'}],
            'kubernetes':         [{'title': 'Kubernetes Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=X48VuDVv0do'}, {'title': 'Kubernetes Crash Course', 'url': 'https://www.youtube.com/watch?v=s_o8dwzRlu4'}],
            'git':                [{'title': 'Git Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=8JJ101D3knE'}, {'title': 'Git and GitHub Crash Course', 'url': 'https://www.youtube.com/watch?v=RGOj5yH7evk'}],
            'html':               [{'title': 'HTML Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=qz0aGYrrlhU'}, {'title': 'HTML Crash Course', 'url': 'https://www.youtube.com/watch?v=UB1O30fR-EE'}],
            'css':                [{'title': 'CSS Tutorial for Beginners', 'url': 'https://www.youtube.com/watch?v=yfoY53QXEnI'}, {'title': 'CSS Crash Course', 'url': 'https://www.youtube.com/watch?v=1Rs2ND1ryYc'}],
            'project management': [{'title': 'Project Management Tutorial', 'url': 'https://www.youtube.com/watch?v=9LSnINglkQA'}, {'title': 'PMP Certification Training', 'url': 'https://www.youtube.com/watch?v=uWPIsaYpY7U'}],
            'agile':              [{'title': 'Agile Methodology Tutorial', 'url': 'https://www.youtube.com/watch?v=8eVXTyIZ1Hs'}, {'title': 'Scrum Master Training', 'url': 'https://www.youtube.com/watch?v=2Vt7Ik8Ublw'}],
        }

        self.static_courses = {
            'python':             {'coursera': [{'title': 'Python for Everybody Specialization', 'url': 'https://www.coursera.org/specializations/python'}, {'title': 'Python 3 Programming Specialization', 'url': 'https://www.coursera.org/specializations/python-3-programming'}], 'udemy': [{'title': 'Complete Python Bootcamp', 'url': 'https://www.udemy.com/course/complete-python-bootcamp/'}, {'title': '100 Days of Code: Python Pro Bootcamp', 'url': 'https://www.udemy.com/course/100-days-of-code/'}]},
            'java':               {'coursera': [{'title': 'Java Programming Specialization', 'url': 'https://www.coursera.org/specializations/java-programming'}, {'title': 'Object Oriented Programming in Java', 'url': 'https://www.coursera.org/learn/object-oriented-java'}], 'udemy': [{'title': 'Java Masterclass 2024', 'url': 'https://www.udemy.com/course/java-the-complete-java-developer-course/'}, {'title': 'Spring & Hibernate for Beginners', 'url': 'https://www.udemy.com/course/spring-hibernate-tutorial/'}]},
            'javascript':         {'coursera': [{'title': 'JavaScript for Web Development', 'url': 'https://www.coursera.org/learn/javascript'}, {'title': 'Full-Stack Web Development with React', 'url': 'https://www.coursera.org/specializations/full-stack-react'}], 'udemy': [{'title': 'The Complete JavaScript Course 2024', 'url': 'https://www.udemy.com/course/the-complete-javascript-course/'}, {'title': 'JavaScript: Understanding the Weird Parts', 'url': 'https://www.udemy.com/course/understand-javascript/'}]},
            'react':              {'coursera': [{'title': 'Front-End Web Development with React', 'url': 'https://www.coursera.org/learn/front-end-react'}, {'title': 'Full Stack Web Development', 'url': 'https://www.coursera.org/specializations/full-stack-react'}], 'udemy': [{'title': 'React - The Complete Guide 2024', 'url': 'https://www.udemy.com/course/react-the-complete-guide-incl-redux/'}, {'title': 'Modern React with Redux', 'url': 'https://www.udemy.com/course/react-redux/'}]},
            'sql':                {'coursera': [{'title': 'Introduction to Structured Query Language', 'url': 'https://www.coursera.org/learn/intro-sql'}, {'title': 'SQL for Data Science', 'url': 'https://www.coursera.org/learn/sql-for-data-science'}], 'udemy': [{'title': 'The Complete SQL Bootcamp', 'url': 'https://www.udemy.com/course/the-complete-sql-bootcamp/'}, {'title': 'SQL - MySQL for Data Analytics', 'url': 'https://www.udemy.com/course/sql-mysql-for-data-analytics-and-business-intelligence/'}]},
            'aws':                {'coursera': [{'title': 'AWS Cloud Solutions Architect', 'url': 'https://www.coursera.org/professional-certificates/aws-cloud-solutions-architect'}, {'title': 'AWS Fundamentals Specialization', 'url': 'https://www.coursera.org/specializations/aws-fundamentals'}], 'udemy': [{'title': 'AWS Certified Solutions Architect Associate 2024', 'url': 'https://www.udemy.com/course/aws-certified-solutions-architect-associate-saa-c03/'}, {'title': 'Ultimate AWS Certified Developer Associate', 'url': 'https://www.udemy.com/course/aws-certified-developer-associate-dva-c01/'}]},
            'machine learning':   {'coursera': [{'title': 'Machine Learning Specialization by Andrew Ng', 'url': 'https://www.coursera.org/specializations/machine-learning-introduction'}, {'title': 'Applied Machine Learning in Python', 'url': 'https://www.coursera.org/learn/python-machine-learning'}], 'udemy': [{'title': 'Machine Learning A-Z', 'url': 'https://www.udemy.com/course/machinelearning/'}, {'title': 'Python for ML & Data Science Masterclass', 'url': 'https://www.udemy.com/course/python-for-machine-learning-data-science-masterclass/'}]},
            'data science':       {'coursera': [{'title': 'IBM Data Science Professional Certificate', 'url': 'https://www.coursera.org/professional-certificates/ibm-data-science'}, {'title': 'Applied Data Science with Python', 'url': 'https://www.coursera.org/specializations/data-science-python'}], 'udemy': [{'title': 'The Data Science Course: Complete Bootcamp', 'url': 'https://www.udemy.com/course/the-data-science-course-complete-data-science-bootcamp/'}, {'title': 'Python for Data Science and ML Bootcamp', 'url': 'https://www.udemy.com/course/python-for-data-science-and-machine-learning-bootcamp/'}]},
            'node':               {'coursera': [{'title': 'Server-side Development with NodeJS', 'url': 'https://www.coursera.org/learn/server-side-nodejs'}, {'title': 'Full Stack Web Development', 'url': 'https://www.coursera.org/specializations/full-stack-react'}], 'udemy': [{'title': 'The Complete Node.js Developer Course', 'url': 'https://www.udemy.com/course/the-complete-nodejs-developer-course-2/'}, {'title': 'NodeJS - The Complete Guide', 'url': 'https://www.udemy.com/course/nodejs-the-complete-guide/'}]},
            'docker':             {'coursera': [{'title': 'Introduction to Containers with Docker', 'url': 'https://www.coursera.org/learn/ibm-containers-docker-kubernetes-openshift'}, {'title': 'DevOps on AWS', 'url': 'https://www.coursera.org/specializations/aws-devops'}], 'udemy': [{'title': 'Docker & Kubernetes: The Practical Guide', 'url': 'https://www.udemy.com/course/docker-kubernetes-the-practical-guide/'}, {'title': 'Docker Mastery: with Kubernetes + Swarm', 'url': 'https://www.udemy.com/course/docker-mastery/'}]},
            'kubernetes':         {'coursera': [{'title': 'Getting Started with Google Kubernetes Engine', 'url': 'https://www.coursera.org/learn/google-kubernetes-engine'}, {'title': 'DevOps on AWS', 'url': 'https://www.coursera.org/specializations/aws-devops'}], 'udemy': [{'title': 'Kubernetes for the Absolute Beginners', 'url': 'https://www.udemy.com/course/learn-kubernetes/'}, {'title': 'Certified Kubernetes Administrator (CKA)', 'url': 'https://www.udemy.com/course/certified-kubernetes-administrator-with-practice-tests/'}]},
            'git':                {'coursera': [{'title': 'Version Control with Git', 'url': 'https://www.coursera.org/learn/version-control-with-git'}, {'title': 'Introduction to Git and GitHub', 'url': 'https://www.coursera.org/learn/introduction-git-github'}], 'udemy': [{'title': 'Git Complete: The Definitive Guide', 'url': 'https://www.udemy.com/course/git-complete/'}, {'title': 'The Git & Github Bootcamp', 'url': 'https://www.udemy.com/course/git-and-github-bootcamp/'}]},
            'html':               {'coursera': [{'title': 'Introduction to Web Development', 'url': 'https://www.coursera.org/learn/web-development'}, {'title': 'HTML, CSS, and Javascript for Web Developers', 'url': 'https://www.coursera.org/learn/html-css-javascript-for-web-developers'}], 'udemy': [{'title': 'Build Responsive Websites with HTML and CSS', 'url': 'https://www.udemy.com/course/design-and-develop-a-killer-website-with-html5-and-css3/'}, {'title': 'The Web Developer Bootcamp 2024', 'url': 'https://www.udemy.com/course/the-web-developer-bootcamp/'}]},
            'css':                {'coursera': [{'title': 'Introduction to Web Development', 'url': 'https://www.coursera.org/learn/web-development'}, {'title': 'HTML, CSS, and Javascript for Web Developers', 'url': 'https://www.coursera.org/learn/html-css-javascript-for-web-developers'}], 'udemy': [{'title': 'Advanced CSS and Sass', 'url': 'https://www.udemy.com/course/advanced-css-and-sass/'}, {'title': 'CSS - The Complete Guide 2024', 'url': 'https://www.udemy.com/course/css-the-complete-guide-incl-flexbox-grid-sass/'}]},
            'project management': {'coursera': [{'title': 'Google Project Management Certificate', 'url': 'https://www.coursera.org/professional-certificates/google-project-management'}, {'title': 'Project Management Principles and Practices', 'url': 'https://www.coursera.org/specializations/project-management'}], 'udemy': [{'title': 'PMP Exam Prep Seminar', 'url': 'https://www.udemy.com/course/pmp-pmbok6-exam/'}, {'title': 'Project Management Professional Certification', 'url': 'https://www.udemy.com/course/project-management-professional/'}]},
            'agile':              {'coursera': [{'title': 'Agile Development Specialization', 'url': 'https://www.coursera.org/specializations/agile-development'}, {'title': 'Agile with Atlassian Jira', 'url': 'https://www.coursera.org/learn/agile-atlassian-jira'}], 'udemy': [{'title': 'Agile Crash Course', 'url': 'https://www.udemy.com/course/agile-crash-course/'}, {'title': 'Scrum Certification Prep + Scrum Master Training', 'url': 'https://www.udemy.com/course/scrum-certification/'}]},
        }

    def fetch_youtube(self, skill, max_results=2):
        if not YOUTUBE_API_KEY:
            return self.fallback_youtube.get(skill, [])
        try:
            params = {
                'part': 'snippet',
                'q': f'{skill} tutorial for beginners',
                'type': 'video',
                'maxResults': max_results,
                'relevanceLanguage': 'en',
                'key': YOUTUBE_API_KEY
            }
            resp = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=5)
            resp.raise_for_status()
            items = resp.json().get('items', [])
            return [
                {
                    'title': item['snippet']['title'],
                    'url': f"https://www.youtube.com/watch?v={item['id']['videoId']}"
                }
                for item in items if item.get('id', {}).get('videoId')
            ] or self.fallback_youtube.get(skill, [])
        except Exception:
            return self.fallback_youtube.get(skill, [])

    def generate_learning_path(self, missing_skills):
        learning_path = []
        for skill in missing_skills:
            static = self.static_courses.get(skill, {})
            learning_path.append({
                'skill': skill,
                'courses': {
                    'youtube': self.fetch_youtube(skill),
                    'coursera': static.get('coursera', []),
                    'udemy': static.get('udemy', [])
                }
            })
        return learning_path

    def get_skill_priority(self, missing_skills, job_description):
        job_lower = job_description.lower()
        return sorted(missing_skills, key=lambda x: job_lower.count(x), reverse=True)
