# WhatIf AI — Future Decision Simulator

Commercial-grade decision simulation platform for e-commerce and retail businesses.

## Milestone 1: Architecture & Local Foundation

This milestone establishes:
- **Backend:** Modular FastAPI application with environment configuration, CORS, and `/api/v1/health`.
- **Frontend:** React 18 + Vite 5 + Tailwind CSS 3.4 dashboard shell with React Router, Axios, Recharts, Lucide React, and a dark futuristic neon enterprise theme.

Database integration (Neon PostgreSQL) and ML/simulation pipelines will be introduced in subsequent milestones.

## Local Setup (Windows PowerShell)

### 1. Backend
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

- Backend API health check: `http://127.0.0.1:8000/api/v1/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`
- Frontend application: `http://localhost:5173`
