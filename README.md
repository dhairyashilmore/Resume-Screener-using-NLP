# Resume Screening System

An NLP-based resume screening system that analyzes and ranks resumes against job descriptions using text similarity and skill matching.

## Features

- **Text Preprocessing** — Tokenization, stop-word removal, and lemmatization using NLTK
- **TF-IDF Similarity** — Converts text to numerical vectors and computes cosine similarity using Scikit-learn
- **Skill Extraction** — Pattern-based matching across 100+ skills in 6 categories
- **Composite Scoring** — 50% content similarity + 50% skill match = overall score
- **Multi-format Support** — Upload PDF, DOCX, or TXT resumes
- **CSV Export** — Download ranked results

## Tech Stack

- **Python** — Core language
- **Flask** — Web framework
- **NLTK** — NLP preprocessing (tokenization, lemmatization, stopwords)
- **Scikit-learn** — TF-IDF vectorization and cosine similarity
- **Pandas** — Data processing and ranking
- **PyPDF2 / python-docx** — Resume file parsing

## Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## How It Works

1. Paste a job description and upload resumes
2. Text is cleaned (stopwords removed, words lemmatized)
3. TF-IDF converts text to numbers, cosine similarity compares them
4. Skills are extracted and matched against job requirements
5. Candidates are ranked by composite score

## Project Structure

```
├── app.py                  # Flask backend + NLP engine
├── requirements.txt        # Dependencies
├── templates/
│   └── index.html          # Frontend UI
├── static/
│   ├── css/style.css       # Stylesheet
│   └── js/app.js           # Frontend logic
└── uploads/                # Uploaded resume storage
```
