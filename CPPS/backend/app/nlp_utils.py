import io
import re
from typing import Tuple, List, Set

import spacy
from sentence_transformers import SentenceTransformer, util
from spacy.matcher import PhraseMatcher

# Lazy load
_nlp_model = None
_sbert_model = None

# A lightweight skills keyword list; extend as needed
DEFAULT_SKILLS = {
    # languages
    "python","java","c","c++","c#","go","rust","javascript","typescript","sql","r","scala","matlab",
    # web/frontend
    "react","next.js","redux","vue","angular","svelte","html","css","tailwind","sass","less",
    # backend
    "node","express","fastapi","django","flask","spring","spring boot",".net","laravel","rails","graphql","rest",
    # data
    "postgresql","mysql","mongodb","redis","elasticsearch","snowflake","bigquery","hive","spark","hadoop","kafka",
    # devops
    "docker","kubernetes","helm","terraform","ansible","jenkins","gitlab ci","github actions","ci/cd","linux","bash",
    # cloud
    "aws","azure","gcp","ec2","s3","lambda","cloud functions","cloud run","app engine",
    # ml/ai
    "nlp","computer vision","pandas","numpy","scipy","sklearn","xgboost","lightgbm","pytorch","tensorflow","keras","transformers",
    "sentence-bert","bert","hugging face","llm","langchain","openai api","vector search","faiss","milvus",
    # testing
    "pytest","jest","cypress","playwright","selenium",
    # tooling
    "git","jira","confluence","datadog","prometheus","grafana"
}


def _get_spacy():
    global _nlp_model
    if _nlp_model is None:
        try:
            _nlp_model = spacy.load("en_core_web_sm")
        except OSError:
            # If model is not installed at runtime, fallback to blank english (less accurate)
            _nlp_model = spacy.blank("en")
    return _nlp_model


def _get_sbert():
    global _sbert_model
    if _sbert_model is None:
        _sbert_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _sbert_model


def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or " ").strip()
    return text


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    name_lower = (filename or "").lower()
    if name_lower.endswith(".pdf"):
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(file_bytes))
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            return _clean_text(" ".join(pages))
        except Exception:
            return _clean_text(file_bytes.decode(errors="ignore"))
    if name_lower.endswith(".docx"):
        try:
            import docx
            doc = docx.Document(io.BytesIO(file_bytes))
            return _clean_text(" ".join([p.text for p in doc.paragraphs]))
        except Exception:
            return _clean_text(file_bytes.decode(errors="ignore"))
    # Fallback assume text
    return _clean_text(file_bytes.decode(errors="ignore"))


def extract_text_from_string(s: str) -> str:
    return _clean_text(s or "")


def compute_placement_score_and_missing_skills(resume_text: str, jd_text: str) -> Tuple[float, List[str]]:
    nlp = _get_spacy()
    sbert = _get_sbert()

    resume_doc = nlp(resume_text)
    jd_doc = nlp(jd_text)

    resume_clean = resume_doc.text
    jd_clean = jd_doc.text

    # Embeddings and cosine similarity
    resume_emb = sbert.encode(resume_clean, convert_to_tensor=True, normalize_embeddings=True)
    jd_emb = sbert.encode(jd_clean, convert_to_tensor=True, normalize_embeddings=True)
    similarity = util.cos_sim(resume_emb, jd_emb).item()
    placement_percentage = max(0.0, min(1.0, similarity)) * 100.0

    # Skills detection using PhraseMatcher + keyword fallback + simple NER/noun chunks
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(s) for s in sorted(DEFAULT_SKILLS, key=len, reverse=True)]
    matcher.add("SKILL", patterns)

    def extract_skills(doc) -> Set[str]:
        found: Set[str] = set()
        # phrase matches
        for _, start, end in matcher(doc):
            found.add(doc[start:end].text.lower())
        # keywords fallback
        lower = doc.text.lower()
        for sk in DEFAULT_SKILLS:
            if sk in lower:
                found.add(sk)
        # noun chunks heuristic
        for chunk in getattr(doc, "noun_chunks", []):
            text = chunk.text.lower().strip()
            if text in DEFAULT_SKILLS:
                found.add(text)
        # simple NER heuristic for skills framed as ORG/PRODUCT
        for ent in getattr(doc, "ents", []):
            if ent.label_ in {"ORG","PRODUCT","LANGUAGE"}:
                t = ent.text.lower()
                if t in DEFAULT_SKILLS:
                    found.add(t)
        return found

    resume_skills = extract_skills(resume_doc)
    jd_skills = extract_skills(jd_doc)
    missing_skills = sorted(list(jd_skills - resume_skills))

    return placement_percentage, missing_skills


