# Aixphonic AI Company OS

**Founder & CEO:** Srikanth  
**Vision:** Architecting the Global Intelligence Era  
**Architecture:** Monorepo + Modular Backend + Distributed Workers (22 AI Employees, 5 Primary + 7 Fallback Model Endpoints)

## Quick Start (Backend + Live Dashboard at http://127.0.0.1:8000/)
```powershell
uvicorn services.api.app.main:app --reload --port 8000
```

## Run Full Automated Test Suite
```powershell
python -m pytest tests/ -v
```
