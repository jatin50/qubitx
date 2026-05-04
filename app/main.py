from fastapi import FastAPI, UploadFile, File, Form
from celery.result import AsyncResult
from app.tasks import process_resume, process_bulk_resumes
from app.celery_app import celery
import shutil
import os
import uuid

app = FastAPI(title="MatchWise API 🚀")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ---------------- HEALTH ---------------- #

@app.get("/health")
def health():
    return {"status": "ok", "service": "MatchWise API"}


# ---------------- HOME ---------------- #

@app.get("/")
def home():
    return {
        "message": "MatchWise semantic matching engine running ✅",
        "features": [
            "Semantic resume ↔ JD matching",
            "Skill gap detection",
            "AI learning roadmap",
            "Async processing with Celery",
            "Bulk analysis for 1000 resumes"
        ]
    }


# ---------------- SINGLE ANALYZE ---------------- #

@app.post("/analyze")
async def analyze(resume: UploadFile = File(...), jd: str = Form(...)):

    unique_name = f"{uuid.uuid4()}_{resume.filename}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(resume.file, buffer)

    task = process_resume.delay(file_path, jd)

    return {
        "task_id": task.id,
        "message": "Resume uploaded. AI analysis started 🚀"
    }


# ---------------- BULK ANALYZE (🔥 FOR 1000 RESUMES) ---------------- #

@app.post("/bulk-analyze")
async def bulk_analyze(
    resumes: list[UploadFile] = File(...),
    jd: str = Form(...)
):

    file_paths = []

    for resume in resumes:
        unique_name = f"{uuid.uuid4()}_{resume.filename}"
        file_path = os.path.join(UPLOAD_DIR, unique_name)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(resume.file, buffer)

        file_paths.append(file_path)

    task = process_bulk_resumes.delay(file_paths, jd)

    return {
        "task_id": task.id,
        "total_resumes": len(file_paths),
        "message": "Bulk AI analysis started 🚀"
    }


# ---------------- RESULT ---------------- #

@app.get("/result/{task_id}")
def get_result(task_id: str):

    task = AsyncResult(task_id, app=celery)

    # 🔄 still processing
    if task.status in ["PENDING", "STARTED"]:
        return {
            "status": task.status,
            "message": "Analyzing resume with AI…"
        }

    # ❌ failed
    if task.status == "FAILURE":
        return {
            "status": "FAILED",
            "message": "Something went wrong during processing"
        }

    result = task.result

    # ⭐ BULK RESULT FORMAT
    if isinstance(result, list):
        return {
            "status": "SUCCESS",
            "total_candidates": len(result),
            "top_matches": sorted(
                result,
                key=lambda x: x["match_score"],
                reverse=True
            )[:10]
        }

    # ⭐ SINGLE RESULT FORMAT
    return {
        "status": "SUCCESS",
        "match_score": result["match_score"],
        "summary": get_demo_summary(result["match_score"]),
        "matched_skills": result["matched_skills"][:5],
        "missing_skills": result["missing_skills"][:5],
        "roadmap": result["roadmap"]
    }


# ---------------- DEMO SUMMARY ---------------- #

def get_demo_summary(score: float):

    if score > 0.75:
        return "Excellent match – strong alignment with the job role"

    if score > 0.60:
        return "Good match – your profile fits most requirements"

    if score > 0.45:
        return "Moderate match – a few key skills missing"

    return "Low match – upskilling recommended"
