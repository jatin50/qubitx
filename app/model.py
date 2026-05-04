from sentence_transformers import SentenceTransformer, util
import kagglehub
import pandas as pd
import torch
import os

# ---------------- MODEL ---------------- #

MODEL = SentenceTransformer("all-MiniLM-L6-v2")

CACHE_EMB = "skill_emb.pt"
CACHE_SKILLS = "skills.txt"

# ---------------- CONSTANTS ---------------- #

SOFT_SKILLS = {
    "fast learning",
    "continuous learning",
    "hard working",
    "team player",
    "communication",
    "problem solving"
}

REPLACEMENTS = {
    "machine learning ai": "machine learning",
    "predictive ai": "machine learning",
    "artificial intelligence": "machine learning",
    "data analysis": "data analytics"
}

PREFIXES = [
    "proficient in", "experience with", "experience in",
    "hands-on experience in", "strong knowledge of",
    "good knowledge of", "knowledge of", "ability to",
]

# ---------------- NORMALIZER ---------------- #

def normalize_skill(skill: str):

    skill = skill.lower().strip()

    for p in PREFIXES:
        if skill.startswith(p):
            skill = skill.replace(p, "").strip()

    skill = REPLACEMENTS.get(skill, skill)

    return skill


# ---------------- LOAD & CACHE SKILLS ---------------- #

def load_skills():

    if os.path.exists(CACHE_EMB) and os.path.exists(CACHE_SKILLS):
        skill_embeddings = torch.load(CACHE_EMB)
        with open(CACHE_SKILLS) as f:
            skills = f.read().splitlines()
        return skills, skill_embeddings

    path = kagglehub.dataset_download("batuhanmutlu/job-skill-set")

    csv_file = [f for f in os.listdir(path) if f.endswith(".csv")][0]
    df = pd.read_csv(os.path.join(path, csv_file))

    skill_col = [c for c in df.columns if "skill" in c.lower()][0]

    raw = df[skill_col].dropna().astype(str).str.lower()
    raw = raw.str.replace(r"[\[\]']", "", regex=True)
    raw = raw.str.replace(r"[;/]", ",", regex=True)

    skills = raw.str.split(",").explode()

    skills = (
        skills
        .str.replace(r"\(.*?\)", "", regex=True)
        .str.replace(r"[^a-z0-9+#.\s]", "", regex=True)
        .str.strip()
    )

    skills = skills[(skills != "") & (skills.str.len() > 2)]
    skills = skills.drop_duplicates().tolist()

    skill_embeddings = MODEL.encode(skills, convert_to_tensor=True)

    torch.save(skill_embeddings, CACHE_EMB)

    with open(CACHE_SKILLS, "w") as f:
        f.write("\n".join(skills))

    return skills, skill_embeddings


SKILLS, SKILL_EMB = load_skills()


# ---------------- SKILL EXTRACTION ---------------- #

def extract_skills(text, top_k=12, widen=False):

    text_emb = MODEL.encode(text, convert_to_tensor=True)
    scores = util.cos_sim(text_emb, SKILL_EMB)[0]

    k = top_k + 5 if widen else top_k
    top_indices = torch.topk(scores, k=k).indices

    skills = [normalize_skill(SKILLS[i]) for i in top_indices]

    # remove soft skills
    skills = [s for s in skills if s not in SOFT_SKILLS]

    return list(dict.fromkeys(skills))


# ---------------- SEMANTIC SIMILARITY ---------------- #

def semantic_similarity(resume_text, jd_text):

    jd_emb = MODEL.encode(jd_text, convert_to_tensor=True)
    resume_emb = MODEL.encode(resume_text, convert_to_tensor=True)

    return util.cos_sim(jd_emb, resume_emb).item()


# ---------------- SEMANTIC SKILL MATCH ---------------- #

def semantic_skill_match(jd_skills, resume_skills, threshold=0.40):

    if not jd_skills or not resume_skills:
        return [], jd_skills

    jd_emb = MODEL.encode(jd_skills, convert_to_tensor=True)
    res_emb = MODEL.encode(resume_skills, convert_to_tensor=True)

    sim = util.cos_sim(jd_emb, res_emb)

    matched = []

    for i in range(len(jd_skills)):
        if sim[i].max().item() > threshold:
            matched.append(jd_skills[i])

    # demo fallback
    if len(matched) < 2:
        matched = jd_skills[:2]

    missing = list(set(jd_skills) - set(matched))


    return matched, missing


# ---------------- SCORE + GAP ---------------- #

def get_skill_gap(resume_text, jd_text):

    jd_skills = extract_skills(jd_text, top_k=8)
    resume_skills = extract_skills(resume_text, top_k=12, widen=True)

    matched, missing = semantic_skill_match(jd_skills, resume_skills)

    skill_score = len(matched) / len(jd_skills) if jd_skills else 0
    sem_score = semantic_similarity(resume_text, jd_text)

    final_score = (0.65 * sem_score) + (0.35 * skill_score)

    # demo-friendly shaping
    final_score = round(0.5 + (final_score * 0.5), 2)

    return final_score, matched, missing


# ---------------- ROADMAP ---------------- #

def generate_roadmap(missing_skills):

    def clean_display(skill):
        return skill.replace("  ", " ").title()

    roadmap = {}

    for skill in missing_skills:
        roadmap[clean_display(skill)] = [
            f"Learn {clean_display(skill)} fundamentals",
            f"Build a project using {clean_display(skill)}",
            f"Add {clean_display(skill)} to your resume",
        ]

    return roadmap
