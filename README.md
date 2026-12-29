# AI Student Attendance & Academic Risk Alert System

A starter full-stack college project using Python Flask, SQLite, HTML, CSS and JavaScript.

## 1. Requirements
- Python 3.10 or newer
- VS Code (recommended)
- Internet connection for Google Fonts and Chart.js CDN in the demo UI

## 2. Setup

### Windows PowerShell
```powershell
cd AI_Student_Risk_System
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

### Windows Command Prompt
```bat
cd AI_Student_Risk_System
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### macOS / Linux
```bash
cd AI_Student_Risk_System
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000/seed-demo once to create sample records, then open http://127.0.0.1:5000/login.

## 3. Demo logins
- Admin: `admin` / `admin123`
- Faculty: `faculty` / `faculty123`
- Student: `student1` / `student123`
- Student: `student2` / `student123`

## 4. First workflow
1. Sign in as faculty.
2. Open Attendance and add present/absent records.
3. Open Academic marks and add internal, quiz and assignment data.
4. Open Risk analysis to view calculated risk indicators.
5. Sign in as a student to view personal indicators and suggestions.
6. Sign in as admin to add student records.

## 5. Risk calculation
Risk score = 0.35 × (100 − attendance%) + 0.40 × (100 − internal%) + 0.15 × (100 − quiz%) + 0.10 × (100 − assignment%).

- 0–29: Low
- 30–59: Medium
- 60–100: High

This is a transparent rule-based baseline for a student project, not a trained or validated AI model. It should not be used as the sole basis for academic decisions. Faculty should verify records and review alerts.

## 6. Important limitations / next development tasks
- Demo accounts and seed route are for local demonstration only. Remove or disable `/seed-demo`, change `SECRET_KEY`, and use strong unique passwords before deployment.
- The starter uses a simple role system. Add account creation, password reset and audit logging before real use.
- The demo student registration page adds student profiles but does not create login credentials automatically.
- The risk calculation currently averages available marks records. It is not yet subject-weighted or term-aware.
- Missing records are currently treated as zero for that indicator. In a real deployment, distinguish missing data from poor performance.
- The ML model file in `ml_models/` is not included because a reliable model requires real, consented, appropriately labelled historical data. Build and evaluate that model as a later project phase.
- Chart.js and Google Fonts are loaded from CDNs; use local copies if the application must work offline.

## 7. Suggested next milestones
1. Add faculty-to-subject assignment and student account creation.
2. Add attendance and marks edit/delete with audit trail.
3. Add CSV import/export and date-range reports.
4. Add validated Random Forest model trained on historical data, with precision, recall, confusion matrix and fairness checks.
5. Add email/in-app notifications and faculty acknowledgement workflow.
