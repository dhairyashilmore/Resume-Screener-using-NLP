"""
Resume Screening System
NLP-based resume analysis and ranking against job descriptions.
Built with Flask, Scikit-learn, Pandas, NLTK.
"""

import os
import re
import json
import uuid
from datetime import datetime

from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Download NLTK data
nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)

app = Flask(__name__)
app.secret_key = 'resume-screener-secret-2025'
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─── NLP Preprocessing ────────────────────────────────────────────────

# Common skills dictionary for extraction
SKILL_CATEGORIES = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go",
        "rust", "swift", "kotlin", "php", "scala", "r", "matlab", "perl", "sql",
        "html", "css", "dart", "lua", "shell", "bash", "powershell"
    ],
    "Frameworks & Libraries": [
        "react", "angular", "vue", "django", "flask", "spring", "express",
        "node.js", "nodejs", ".net", "dotnet", "laravel", "rails", "fastapi",
        "nextjs", "next.js", "tensorflow", "pytorch", "keras", "pandas",
        "numpy", "scikit-learn", "sklearn", "opencv", "selenium", "jquery",
        "bootstrap", "tailwind", "flutter", "react native"
    ],
    "Databases": [
        "mysql", "postgresql", "postgres", "mongodb", "redis", "elasticsearch",
        "oracle", "sqlite", "cassandra", "dynamodb", "firebase", "neo4j",
        "mariadb", "mssql", "sql server", "couchdb"
    ],
    "Cloud & DevOps": [
        "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s",
        "jenkins", "terraform", "ansible", "ci/cd", "github actions", "gitlab",
        "circleci", "nginx", "apache", "linux", "heroku", "vercel", "netlify"
    ],
    "Data & ML": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "computer vision", "data science", "data analysis", "data engineering",
        "big data", "hadoop", "spark", "tableau", "power bi", "etl", "data mining",
        "statistical analysis", "regression", "classification", "clustering",
        "neural networks", "transformers", "bert", "gpt", "llm"
    ],
    "Soft Skills": [
        "leadership", "communication", "teamwork", "problem solving",
        "project management", "agile", "scrum", "time management",
        "critical thinking", "collaboration", "mentoring"
    ]
}

ALL_SKILLS = []
for skills in SKILL_CATEGORIES.values():
    ALL_SKILLS.extend(skills)


class ResumeScreener:
    """NLP-based resume screening and ranking engine."""

    def __init__(self):
        self.lemmatizer = WordNetLemmatizer()
        try:
            self.stop_words = set(stopwords.words('english'))
        except LookupError:
            nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('english'))
        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            stop_words='english'
        )

    def preprocess_text(self, text):
        """Clean and preprocess text: tokenize, remove stopwords, lemmatize."""
        # Lowercase
        text = text.lower()
        # Remove special characters but keep spaces
        text = re.sub(r'[^a-zA-Z0-9\s\+\#\.]', ' ', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        # Tokenize
        try:
            tokens = word_tokenize(text)
        except LookupError:
            nltk.download('punkt', quiet=True)
            nltk.download('punkt_tab', quiet=True)
            tokens = word_tokenize(text)

        # Remove stopwords and lemmatize
        tokens = [
            self.lemmatizer.lemmatize(token)
            for token in tokens
            if token not in self.stop_words and len(token) > 1
        ]

        return ' '.join(tokens)

    def extract_skills(self, text):
        """Extract known skills from text."""
        text_lower = text.lower()
        found_skills = {}

        for category, skills in SKILL_CATEGORIES.items():
            matched = []
            for skill in skills:
                # Match whole word or phrase
                pattern = r'\b' + re.escape(skill) + r'\b'
                if re.search(pattern, text_lower):
                    matched.append(skill.title())
            if matched:
                found_skills[category] = matched

        return found_skills

    def extract_experience_years(self, text):
        """Try to extract years of experience from resume text."""
        patterns = [
            r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)',
            r'experience\s*(?:of)?\s*(\d+)\+?\s*(?:years?|yrs?)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return int(match.group(1))
        return None

    def extract_education(self, text):
        """Extract education level from resume text."""
        text_lower = text.lower()
        education_levels = [
            ("PhD", ["ph.d", "phd", "doctorate", "doctoral"]),
            ("Master's", ["master", "m.s.", "m.sc", "mba", "m.tech", "mtech"]),
            ("Bachelor's", ["bachelor", "b.s.", "b.sc", "b.tech", "btech", "b.e.", "bca", "bba"]),
            ("Diploma", ["diploma", "associate"]),
        ]
        found = []
        for level, keywords in education_levels:
            for kw in keywords:
                if kw in text_lower:
                    found.append(level)
                    break
        return found if found else ["Not Detected"]

    def compute_similarity(self, job_description, resumes):
        """
        Compute TF-IDF cosine similarity between job description and resumes.
        Returns similarity scores for each resume.
        """
        # Preprocess all texts
        processed_jd = self.preprocess_text(job_description)
        processed_resumes = [self.preprocess_text(r) for r in resumes]

        # Combine for TF-IDF fitting
        all_texts = [processed_jd] + processed_resumes

        # Compute TF-IDF matrix
        tfidf_matrix = self.vectorizer.fit_transform(all_texts)

        # Compute cosine similarity of each resume against job description
        jd_vector = tfidf_matrix[0:1]
        resume_vectors = tfidf_matrix[1:]

        similarities = cosine_similarity(jd_vector, resume_vectors).flatten()

        return similarities

    def compute_skill_match(self, jd_skills, resume_skills):
        """Compute skill match percentage."""
        jd_skill_set = set()
        for skills in jd_skills.values():
            jd_skill_set.update(s.lower() for s in skills)

        resume_skill_set = set()
        for skills in resume_skills.values():
            resume_skill_set.update(s.lower() for s in skills)

        if not jd_skill_set:
            return 0.0, [], []

        matched = jd_skill_set.intersection(resume_skill_set)
        missing = jd_skill_set - resume_skill_set

        score = len(matched) / len(jd_skill_set) if jd_skill_set else 0
        return score, [s.title() for s in matched], [s.title() for s in missing]

    def screen_resumes(self, job_description, resume_data_list):
        """
        Main screening function.
        Args:
            job_description: str
            resume_data_list: list of dicts with 'name' and 'text'
        Returns:
            DataFrame with screening results
        """
        if not resume_data_list:
            return pd.DataFrame()

        resume_texts = [r['text'] for r in resume_data_list]

        # Compute TF-IDF similarity
        similarities = self.compute_similarity(job_description, resume_texts)

        # Extract JD skills
        jd_skills = self.extract_skills(job_description)

        results = []
        for i, resume in enumerate(resume_data_list):
            # Extract resume skills
            resume_skills = self.extract_skills(resume['text'])

            # Skill match
            skill_score, matched_skills, missing_skills = self.compute_skill_match(
                jd_skills, resume_skills
            )

            # Experience
            experience = self.extract_experience_years(resume['text'])

            # Education
            education = self.extract_education(resume['text'])

            # Composite score (weighted)
            tfidf_score = float(similarities[i])
            composite_score = (tfidf_score * 0.5) + (skill_score * 0.5)

            results.append({
                'candidate_name': resume.get('name', f'Resume {i+1}'),
                'tfidf_score': round(tfidf_score * 100, 1),
                'skill_match_score': round(skill_score * 100, 1),
                'overall_score': round(composite_score * 100, 1),
                'matched_skills': matched_skills,
                'missing_skills': missing_skills,
                'all_skills': resume_skills,
                'experience_years': experience,
                'education': education,
            })

        # Sort by overall score descending
        df = pd.DataFrame(results)
        df = df.sort_values('overall_score', ascending=False).reset_index(drop=True)
        df['rank'] = df.index + 1

        return df


# ─── Flask Routes ──────────────────────────────────────────────────────

screener = ResumeScreener()


def extract_text_from_file(file):
    """Extract text content from uploaded file."""
    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()

    if ext == '.pdf':
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(file)
            text = ''
            for page in reader.pages:
                text += page.extract_text() or ''
            return text
        except Exception as e:
            return f"Error reading PDF: {str(e)}"

    elif ext == '.docx':
        try:
            import docx
            # Save temp file
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_{uuid.uuid4()}_{filename}")
            file.save(temp_path)
            doc = docx.Document(temp_path)
            text = '\n'.join([para.text for para in doc.paragraphs])
            os.remove(temp_path)
            return text
        except Exception as e:
            return f"Error reading DOCX: {str(e)}"

    elif ext == '.txt':
        return file.read().decode('utf-8', errors='ignore')

    else:
        return file.read().decode('utf-8', errors='ignore')


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/screen', methods=['POST'])
def screen_resumes_api():
    """API endpoint to screen resumes against a job description."""
    job_description = request.form.get('job_description', '')

    if not job_description.strip():
        return jsonify({'error': 'Job description is required'}), 400

    resume_data_list = []

    # Handle file uploads
    files = request.files.getlist('resumes')
    for file in files:
        if file and file.filename:
            text = extract_text_from_file(file)
            name = os.path.splitext(secure_filename(file.filename))[0]
            # Clean up the name
            name = name.replace('_', ' ').replace('-', ' ').title()
            resume_data_list.append({'name': name, 'text': text})

    # Handle pasted resume texts
    pasted_resumes = request.form.getlist('pasted_resumes')
    pasted_names = request.form.getlist('pasted_names')

    for i, text in enumerate(pasted_resumes):
        if text.strip():
            name = pasted_names[i] if i < len(pasted_names) and pasted_names[i].strip() else f"Candidate {i+1}"
            resume_data_list.append({'name': name, 'text': text})

    if not resume_data_list:
        return jsonify({'error': 'At least one resume is required'}), 400

    # Run screening
    results_df = screener.screen_resumes(job_description, resume_data_list)

    # Extract JD skills for display
    jd_skills = screener.extract_skills(job_description)

    # Convert to JSON-friendly format
    results = []
    for _, row in results_df.iterrows():
        results.append({
            'rank': int(row['rank']),
            'candidate_name': row['candidate_name'],
            'overall_score': float(row['overall_score']),
            'tfidf_score': float(row['tfidf_score']),
            'skill_match_score': float(row['skill_match_score']),
            'matched_skills': row['matched_skills'],
            'missing_skills': row['missing_skills'],
            'all_skills': row['all_skills'],
            'experience_years': row['experience_years'],
            'education': row['education'],
        })

    return jsonify({
        'success': True,
        'results': results,
        'jd_skills': jd_skills,
        'total_resumes': len(resume_data_list),
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })


@app.route('/api/analyze-jd', methods=['POST'])
def analyze_jd():
    """Analyze a job description and extract skills/requirements."""
    data = request.get_json()
    jd_text = data.get('job_description', '')

    if not jd_text.strip():
        return jsonify({'error': 'Job description is required'}), 400

    skills = screener.extract_skills(jd_text)
    total_skills = sum(len(s) for s in skills.values())

    return jsonify({
        'success': True,
        'skills': skills,
        'total_skills': total_skills
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
