## College Placement Prediction System (CPPS)

End-to-end AI web app predicting placement probability by comparing a student's resume to a job description using Sentence-BERT.

### Stack
- Frontend: React (Vite), Firebase Authentication, Axios
- Backend: FastAPI (ML + CRUD), PostgreSQL (SQLAlchemy)
- ML: spaCy (text), Sentence-BERT all-MiniLM-L6-v2 (embeddings)
- Optional: Convex actions to proxy analytics fetch
- Hosting: Backend on Render, Frontend on Netlify/Convex

### Project Structure
```
backend/
  app/
    main.py
    database.py
    models.py
    schemas.py
    nlp_utils.py
  requirements.txt
  Dockerfile
  render.yaml
frontend/
  index.html
  package.json
  tsconfig.json
  vite.config.ts
  src/
    main.tsx
    App.tsx
    components/Login.tsx
    pages/StudentDashboard.tsx
    pages/AdminDashboard.tsx
    services/api.ts
    services/firebase.ts
convex/
  convex.json
  package.json
  functions/analytics.ts
```

---

## Backend Setup (FastAPI)

### Environment
Set `DATABASE_URL` in a `.env` or environment variable:
```
DATABASE_URL=postgresql+psycopg2://<user>:<password>@<host>:<port>/<db>
```
If not set, it defaults to:
```
postgresql+psycopg2://postgres:postgres@localhost:5432/cpps
```

For authentication & admin gating:
```
ADMIN_EMAILS=admin1@example.com,admin2@example.com
FIREBASE_CREDENTIALS_JSON=/absolute/path/to/firebase-adminsdk.json
```
`FIREBASE_CREDENTIALS_JSON` is optional locally but required if you want to validate Firebase ID tokens on the server. On Render, store this as a Secret File and set the path env var to that file location.

### Install and Run (Local)
```
cd backend
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `GET http://localhost:8000/health`

### Endpoints
- POST `/predict` (multipart form-data)
  - fields: `name`, `email`, `resume_file` (required), `jd_file` OR `jd_text`
  - returns: `{ name, email, placement_percentage, missing_skills[] }`
- GET `/students` (admin)
- GET `/student/{email}` (user)
- POST `/add-record` JSON `{ name, email, placement_percentage, missing_skills[] }` (admin)
- PUT `/student/{email}` JSON same as add-record (admin)
- DELETE `/student/{email}` (admin)
- GET `/admin/stats` (admin)

Tables auto-create on first run: `students`, `admins`, `analytics`.

### Deploy on Render
1. Push repo to GitHub
2. Create new Web Service on Render
3. Select Docker, point to `backend/`
4. Add env var `DATABASE_URL`
5. Health check path: `/health`

---

## Frontend Setup (React + Firebase)

### Environment
Create `frontend/.env` with:
```
VITE_API_BASE_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=YOUR_FIREBASE_API_KEY
VITE_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project-id
VITE_FIREBASE_APP_ID=1:1234567890:web:abcdef123456
VITE_ADMIN_EMAILS=admin@example.com
```
`VITE_ADMIN_EMAILS` is a comma-separated list of admin emails.

Authentication is enforced on the backend. The frontend automatically attaches a Firebase ID token to each API request when the user is signed in (see `src/services/api.ts`).

### Run (Local)
```
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`

### Build
```
npm run build
npm run preview
```

### Deploy (Netlify)
- Build command: `npm run build`
- Publish directory: `dist/`
- Environment: set the same `VITE_*` variables as above

---

## Convex (Optional)
This project includes a minimal Convex action to fetch analytics from the FastAPI backend.
- Set `API_BASE_URL` in Convex environment to your FastAPI base URL.
- Commands:
```
cd convex
npm install
npx convex dev
```

---

## Notes
- The ML model and spaCy model are installed in the backend Dockerfile; if runtime download fails, spaCy falls back to a blank English model.
- Skill extraction uses an expanded skill list plus spaCy PhraseMatcher and light NER/noun-chunk heuristics in `nlp_utils.py`.
- Security: Use Firebase for auth on the client; add auth verification middleware on FastAPI for production (ID token verification) if you need to restrict endpoints by role.


