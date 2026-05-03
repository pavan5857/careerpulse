FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for PyMuPDF
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmupdf-dev gcc g++ && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download BERT model at build time so cold start is instant
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy app code
COPY . .

# Create uploads folder
RUN mkdir -p uploads

# HF Spaces requires port 7860
EXPOSE 7860

CMD ["gunicorn", "--workers=1", "--timeout=300", "--preload", "--bind", "0.0.0.0:7860", "app:app"]
