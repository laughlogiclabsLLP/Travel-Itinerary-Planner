# Running Backend

The Python backend requires Python 3.12.

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

The FastAPI health endpoint is available at `http://localhost:8000/api/v1/health`.

The inherited Django application remains available for compatibility checks:

```powershell
cd backend
python manage.py check
python manage.py runserver
```

# Running React Project

```powershell
npm install
npm run dev
```
