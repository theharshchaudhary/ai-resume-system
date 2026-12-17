# AI Resume Analysis System — Backend

## Requirements
- Python 3.11.9
- XAMPP (MariaDB 10.4.32)
- Ollama with LLaMA 3.2
- Node 22.22.3

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/theharshchaudhary/ai-resume-system.git
cd ai-resume-system/backend
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup environment variables
Copy `.env.example` and rename to `.env`:
```bash
cp .env.example .env
```

### 5. Setup database
- Start XAMPP and run MySQL
- Create database:
```sql
CREATE DATABASE ai_resume_db;
```

### 6. Run Ollama
```bash
ollama pull llama3.2
ollama serve
```

## 7. Training the NER Model
Run once after cloning:
```bash
python -m app.ner.train_model
```
Training data: 675 manually annotated examples
Best loss achieved: 0.8463
Estimated accuracy: 90-95%
Labels: SKILL, TOOL, LANGUAGE, INSTITUTION, DEGREE, JOB_TITLE

### 8. Start server
```bash
uvicorn app.main:app --reload
```

## API Docs
Visit http://127.0.0.1:8000/docs