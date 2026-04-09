import fitz  # PyMuPDF
import docx
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import heapq
import re

# Stop-words for noise elimination
STOP_WORDS = {
    'is','the','at','in','on','and','or','a','an','to','of','for',
    'with','by','from','as','be','was','are','were','has','have',
    'had','it','this','that','these','those','we','our','your'
}

class ResumeProcessor:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.candidates = []

    # ── Phase 1: Format-Specific Extraction ──────────────────────────────────

    def extract_text_from_pdf(self, file_path):
        """PyMuPDF preserves logical text flow across multi-column layouts."""
        try:
            doc = fitz.open(file_path)
            text = "".join(page.get_text() for page in doc)
            doc.close()
            return self._normalize(text)
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")

    def extract_text_from_docx(self, file_path):
        """python-docx navigates XML-based paragraph structure."""
        try:
            doc = docx.Document(file_path)
            raw = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            return self._normalize(raw)
        except Exception as e:
            raise ValueError(f"Error reading DOCX: {str(e)}")

    # ── Text Normalization Pipeline ───────────────────────────────────────────

    def _normalize(self, text):
        """Case folding → punctuation stripping → stop-word removal."""
        text = text.lower()                          # Case folding
        text = re.sub(r'[^a-z0-9\s]', ' ', text)   # Punctuation stripping
        tokens = [w for w in text.split() if w not in STOP_WORDS]  # Stop-word removal
        return ' '.join(tokens)

    # ── Phase 2: Skill Extraction (Regex – literal precision) ────────────────

    def extract_skills(self, text):
        skills_pattern = (
            r'\b(?:python|java|javascript|js|react|reactjs|node\.?js|sql|mysql|'
            r'postgresql|aws|docker|kubernetes|git|html|css|machine learning|ml|ai|'
            r'artificial intelligence|data science|analytics|project management|'
            r'agile|scrum|restful|api|backend|frontend|full.?stack)\b'
        )
        return list(set(re.findall(skills_pattern, text.lower())))

    # ── Phase 3: Semantic Vectorization + Cosine Similarity ──────────────────

    def calculate_similarity(self, resume_text, job_description):
        """all-MiniLM-L6-v2 → 384-dim embeddings → cosine similarity."""
        embeddings = self.model.encode([resume_text, job_description])
        return float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])

    # ── Phase 4: Ranking via Max-Heap ────────────────────────────────────────

    def process_resume(self, file_path, job_description, candidate_name):
        if file_path.endswith('.pdf'):
            resume_text = self.extract_text_from_pdf(file_path)
        elif file_path.endswith('.docx'):
            resume_text = self.extract_text_from_docx(file_path)
        else:
            raise ValueError("Unsupported file format")

        similarity_score = self.calculate_similarity(resume_text, job_description)
        skills = self.extract_skills(resume_text)

        candidate = {
            'name': candidate_name,
            'score': similarity_score,
            'skills': skills,
            'resume_text': resume_text
        }

        heapq.heappush(self.candidates, (-similarity_score, candidate))
        return candidate

    def get_ranked_candidates(self):
        return [c for _, c in sorted(self.candidates, key=lambda x: x[0])]

    # ── Phase 5: Gap Analysis (Regex – 100% certainty) ───────────────────────

    def get_missing_skills(self, candidate_skills, job_description):
        job_skills = self.extract_skills(job_description)
        return [s for s in job_skills if s not in candidate_skills]