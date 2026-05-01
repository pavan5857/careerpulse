import fitz  # PyMuPDF
import docx
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import heapq
import re

SHORTLIST_THRESHOLD = 0.50

STOP_WORDS = {
    'is','the','at','in','on','and','or','a','an','to','of','for',
    'with','by','from','as','be','was','are','were','has','have',
    'had','it','this','that','these','those','we','our','your'
}

# Load once at module level — shared across all requests and workers (via --preload)
_MODEL = SentenceTransformer('all-MiniLM-L6-v2')

class ResumeProcessor:
    def __init__(self):
        self.model = _MODEL  # reuse the already-loaded model, no re-download
        self.candidates = []

    def _normalize(self, text):
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        return ' '.join(w for w in text.split() if w not in STOP_WORDS)

    def extract_text_from_pdf(self, file_path):
        try:
            doc = fitz.open(file_path)
            text = "".join(page.get_text() for page in doc)
            doc.close()
            return text  # raw text preserved for SBERT
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")

    def extract_text_from_docx(self, file_path):
        try:
            doc = docx.Document(file_path)
            raw = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            return raw  # raw text preserved for SBERT
        except Exception as e:
            raise ValueError(f"Error reading DOCX: {str(e)}")
    
    def extract_skills(self, text):
        skills_pattern = r'\b(?:python|java|javascript|js|react|reactjs|node\.?js|sql|mysql|postgresql|aws|docker|kubernetes|git|html|css|machine learning|ml|ai|artificial intelligence|data science|analytics|project management|agile|scrum|restful|api|backend|frontend|full.?stack)\b'
        return list(set(re.findall(skills_pattern, text.lower())))
    
    def _chunk_text(self, text, chunk_size=150, overlap=30):
        """Split text into overlapping word chunks for long-document encoding."""
        words = text.split()
        chunks = []
        step = chunk_size - overlap
        for i in range(0, max(1, len(words) - overlap), step):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:
                chunks.append(chunk)
        return chunks or [text]

    def calculate_similarity(self, resume_text, job_description, sample_resume_texts=None):
        # Encode JD as a single vector
        jd_emb = self.model.encode([job_description])[0]

        # Build benchmark: blend JD with sample resume embeddings if provided
        if sample_resume_texts:
            sample_embs = self.model.encode(sample_resume_texts)
            benchmark = np.mean(np.vstack([jd_emb] + list(sample_embs)), axis=0)
        else:
            benchmark = jd_emb

        # Chunked encoding: score = max similarity across all resume chunks
        chunks = self._chunk_text(resume_text)
        chunk_embs = self.model.encode(chunks)
        sbert_score = float(np.max(cosine_similarity(chunk_embs, [benchmark])))

        # Skill overlap bonus (up to +0.25)
        norm_resume = self._normalize(resume_text)
        norm_jd = self._normalize(job_description)
        resume_skills = set(self.extract_skills(norm_resume))
        job_skills = set(self.extract_skills(norm_jd))

        if job_skills:
            skill_score = len(resume_skills & job_skills) / len(job_skills)
            final = sbert_score + (skill_score * 0.25)
        else:
            final = sbert_score

        return float(min(final, 1.0))
    
    def process_resume(self, file_path, job_description, candidate_name, candidate_email='', sample_resume_texts=None):
        if file_path.endswith('.pdf'):
            resume_text = self.extract_text_from_pdf(file_path)
        elif file_path.endswith('.docx'):
            resume_text = self.extract_text_from_docx(file_path)
        else:
            raise ValueError("Unsupported file format")

        similarity_score = self.calculate_similarity(resume_text, job_description, sample_resume_texts)
        skills = self.extract_skills(self._normalize(resume_text))
        
        candidate = {
            'name': candidate_name,
            'email': candidate_email,
            'score': similarity_score,
            'skills': skills,
            'resume_text': resume_text
        }
        
        heapq.heappush(self.candidates, (-similarity_score, candidate))
        return candidate
    
    def get_ranked_candidates(self):
        return [candidate for _, candidate in sorted(self.candidates, key=lambda x: x[0])]

    def get_shortlisted(self):
        return [c for c in self.get_ranked_candidates() if c['score'] >= SHORTLIST_THRESHOLD]

    def get_rejected(self):
        return [c for c in self.get_ranked_candidates() if c['score'] < SHORTLIST_THRESHOLD]
    
    def get_missing_skills(self, candidate_skills, job_description):
        job_skills = self.extract_skills(self._normalize(job_description))
        return [skill for skill in job_skills if skill not in candidate_skills]