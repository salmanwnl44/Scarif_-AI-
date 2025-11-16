# Render Deployment Fix

## The Problem
Your "Publish Directory" field contains: `gunicorn app:app --bind 0.0.0.0:$PORT`

**This is WRONG!** That command belongs in "Start Command", not "Publish Directory".

## The Solution - Step by Step:

### 1. Build Command Field:
```
pip install -r requirements.txt
```
✅ This is correct in your screenshot

### 2. Publish Directory Field:
```
[DELETE EVERYTHING - LEAVE COMPLETELY EMPTY]
```
❌ Currently has: `gunicorn app:app --bind 0.0.0.0:$PORT`
✅ Should be: **EMPTY** (no text at all)

**Important:** 
- The "Publish Directory" field is ONLY for static sites (like React builds)
- Python/Flask apps DON'T USE THIS FIELD
- Delete the gunicorn command from here

### 3. Where Does the Gunicorn Command Go?
It goes in **Start Command** (not shown in your screenshot, but it's below Publish Directory)

Look for a field called **"Start Command"** and put:
```
gunicorn app:app --bind 0.0.0.0:$PORT
```

### Summary of All Fields:

```
Root Directory:    [LEAVE EMPTY]
Build Command:     pip install -r requirements.txt
Publish Directory: [LEAVE EMPTY] ← DELETE the gunicorn command!
Start Command:     gunicorn app:app --bind 0.0.0.0:$PORT
```

### Why This Happens:

- **Publish Directory** is for static sites (HTML/CSS/JS only)
- Python Flask apps don't need a publish directory
- Gunicorn runs the Python app directly from the code
- Setting it to "python app.py" makes Render look for a folder, not run Python

### Files Already Created:

✅ `render.yaml` - Auto-deployment configuration
✅ `Procfile` - Heroku-compatible deployment config
✅ `runtime.txt` - Python version specification
✅ `requirements.txt` - Updated with gunicorn
✅ `app.py` - Updated to use PORT environment variable

### Next Steps:

1. **Clear the Publish Directory in Render settings**
2. **Redeploy** (Manual Deploy → Deploy latest commit)
3. **Check logs** for any other errors
4. **Add environment variables** (API keys)

### Environment Variables to Add:

```
GENAI_API_KEY=your_google_api_key
GROQ_API_KEY=your_groq_api_key
AI_PROVIDER=groq
FLASK_SECRET_KEY=random-secret-key
```

### Test Commands Locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Test with gunicorn (production server)
gunicorn app:app --bind 0.0.0.0:5000

# Should work at http://localhost:5000
```
