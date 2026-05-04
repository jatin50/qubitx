from app.celery_app import celery
import os


# ---------------- SINGLE RESUME ---------------- #

@celery.task(bind=True)
def process_resume(self, file_path, jd_text):

    from app.model import get_skill_gap
    from app.utils import extract_text
    from app.roadmap import generate_roadmap

    try:
        resume_text = extract_text(file_path)

        score, matched, missing = get_skill_gap(resume_text, jd_text)

        roadmap = generate_roadmap(missing)

        return {
            "match_score": score,
            "matched_skills": matched,
            "missing_skills": missing,
            "roadmap": roadmap,
        }

    finally:
        # 🧹 cleanup uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)


# ---------------- BULK RESUME PROCESSING ---------------- #

@celery.task(bind=True)
def process_bulk_resumes(self, file_paths, jd_text):

    from app.model import get_skill_gap
    from app.utils import extract_text

    results = []
    total = len(file_paths)

    for i, path in enumerate(file_paths):

        resume_text = extract_text(path)

        score, matched, missing = get_skill_gap(resume_text, jd_text)

        results.append({
            "filename": os.path.basename(path),
            "match_score": score,
            "matched_skills": matched[:5],
            "missing_skills": missing[:5],
        })

        # 📊 update progress for frontend
        self.update_state(
            state="PROGRESS",
            meta={
                "current": i + 1,
                "total": total,
                "percent": int(((i + 1) / total) * 100)
            }
        )

        # 🧹 cleanup
        if os.path.exists(path):
            os.remove(path)

    # 🏆 return ranked candidates
    results = sorted(results, key=lambda x: x["match_score"], reverse=True)

    return results
