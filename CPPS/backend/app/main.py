from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict
from .database import engine, Base, get_db
from .models import Student, Admin, Analytics
from .schemas import PredictResponse, AddRecordRequest, StudentOut, AdminStats
from .nlp_utils import extract_text_from_file, extract_text_from_string, compute_placement_score_and_missing_skills
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
import io
from .auth import require_user, require_admin

Base.metadata.create_all(bind=engine)

app = FastAPI(title="College Placement Prediction System")

# Adjust origins as needed for your frontend domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
async def predict_endpoint(
    resume_file: Optional[UploadFile] = File(None),
    jd_file: Optional[UploadFile] = File(None),
    jd_text: Optional[str] = Form(None),
    name: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db),
    _user=Depends(require_user),
):
    if not resume_file:
        raise HTTPException(status_code=400, detail="resume_file is required")

    # Read and extract
    resume_bytes = await resume_file.read()
    resume_text = extract_text_from_file(resume_bytes, resume_file.filename)

    if jd_file:
        jd_bytes = await jd_file.read()
        jd_data = extract_text_from_file(jd_bytes, jd_file.filename)
    elif jd_text:
        jd_data = extract_text_from_string(jd_text)
    else:
        raise HTTPException(status_code=400, detail="Provide jd_file or jd_text")

    placement_percentage, missing_skills = compute_placement_score_and_missing_skills(
        resume_text, jd_data
    )

    # Upsert student record
    student = db.query(Student).filter(Student.email == email).first()
    if student is None:
        student = Student(
            name=name,
            email=email,
            placement_percentage=placement_percentage,
            missing_skills="|".join(missing_skills),
        )
        db.add(student)
    else:
        student.name = name
        student.placement_percentage = placement_percentage
        student.missing_skills = "|".join(missing_skills)
    db.commit()
    db.refresh(student)

    return PredictResponse(
        name=student.name,
        email=student.email,
        placement_percentage=student.placement_percentage,
        missing_skills=missing_skills,
    )


@app.get("/students", response_model=List[StudentOut])
def list_students(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    students = db.query(Student).order_by(desc(Student.updated_at)).all()
    return [
        StudentOut(
            name=s.name,
            email=s.email,
            placement_percentage=s.placement_percentage,
            missing_skills=s.missing_skills.split("|") if s.missing_skills else [],
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in students
    ]


@app.get("/student/{email}", response_model=StudentOut)
def get_student(email: str, db: Session = Depends(get_db), _user=Depends(require_user)):
    s = db.query(Student).filter(Student.email == email).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentOut(
        name=s.name,
        email=s.email,
        placement_percentage=s.placement_percentage,
        missing_skills=s.missing_skills.split("|") if s.missing_skills else [],
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


@app.post("/add-record", response_class=JSONResponse)
def add_record(payload: AddRecordRequest, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    student = db.query(Student).filter(Student.email == payload.email).first()
    if student is None:
        student = Student(
            name=payload.name,
            email=payload.email,
            placement_percentage=payload.placement_percentage,
            missing_skills="|".join(payload.missing_skills or []),
        )
        db.add(student)
    else:
        student.name = payload.name
        student.placement_percentage = payload.placement_percentage
        student.missing_skills = "|".join(payload.missing_skills or [])
    db.commit()
    return JSONResponse({"status": "ok"})


@app.delete("/student/{email}", response_class=JSONResponse)
def delete_student(email: str, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    s = db.query(Student).filter(Student.email == email).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(s)
    db.commit()
    return JSONResponse({"status": "deleted"})

@app.put("/student/{email}", response_model=StudentOut)
def update_student(email: str, payload: AddRecordRequest, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    s = db.query(Student).filter(Student.email == email).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    s.name = payload.name
    s.placement_percentage = payload.placement_percentage
    s.missing_skills = "|".join(payload.missing_skills or [])
    db.commit()
    db.refresh(s)
    return StudentOut(
        name=s.name,
        email=s.email,
        placement_percentage=s.placement_percentage,
        missing_skills=s.missing_skills.split("|") if s.missing_skills else [],
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


@app.get("/admin/stats", response_model=AdminStats)
def admin_stats(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    total_students = db.query(func.count(Student.id)).scalar() or 0
    avg_rate = db.query(func.avg(Student.placement_percentage)).scalar()
    avg_rate_value = float(avg_rate) if avg_rate is not None else 0.0

    # Collect missing skills from all students
    skills_counter: Dict[str, int] = {}
    for s in db.query(Student).all():
        if s.missing_skills:
            for sk in s.missing_skills.split("|"):
                skn = sk.strip().lower()
                if not skn:
                    continue
                skills_counter[skn] = skills_counter.get(skn, 0) + 1

    # top 10 most common missing skills
    common_missing_skills = sorted(skills_counter.items(), key=lambda x: x[1], reverse=True)[:10]
    common_missing_skills = [k for k, _ in common_missing_skills]

    # Store or update analytics snapshot
    analytics = db.query(Analytics).first()
    if analytics is None:
        analytics = Analytics(
            avg_placement_rate=avg_rate_value,
            total_students=total_students,
            common_missing_skills="|".join(common_missing_skills),
        )
        db.add(analytics)
    else:
        analytics.avg_placement_rate = avg_rate_value
        analytics.total_students = total_students
        analytics.common_missing_skills = "|".join(common_missing_skills)
    db.commit()

    return AdminStats(
        avg_placement_rate=avg_rate_value,
        total_students=total_students,
        common_missing_skills=common_missing_skills,
    )


