# Scarif - AI Database Editor
## Deployment Guide for Render

### Quick Deploy Steps

1. **Connect Repository**
   - Go to [Render Dashboard](https://dashboard.render.com/)
   - Click "New +" → "Web Service"
   - Connect your GitHub repository

2. **Configure Service**
   - **Name**: `scarif-ai-database-editor`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance Type**: Free or Starter

3. **Environment Variables** (Add in Render Dashboard)
   ```
   GENAI_API_KEY=your_google_api_key_here
   GROQ_API_KEY=your_groq_api_key_here
   AI_PROVIDER=groq
   GENAI_MODEL=gemini-2.5-flash
   GROQ_MODEL=llama-3.3-70b-versatile
   SQL_WORD_LIMIT=100
   USE_CONTEXT_RETRIEVAL=true
   DATABASE_PATH=db/example.db
   FLASK_SECRET_KEY=auto-generated
   ```

4. **Important Settings**
   - **Root Directory**: Leave blank (root of repo)
   - **Publish Directory**: Leave blank or remove if set
   - **Auto-Deploy**: Enable for automatic deployments on git push

### Alternative: render.yaml Deployment

If you have `render.yaml` in your repo root, Render will auto-detect it:

```yaml
services:
  - type: web
    name: scarif-ai-database-editor
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn app:app --bind 0.0.0.0:$PORT
```

### Troubleshooting

**Error: "Publish directory python app.py does not exist!"**
- **Solution**: Remove or clear the "Publish Directory" field in Render settings
- The publish directory is for static sites, not Python apps
- Leave it blank for Flask/Python applications

**Error: "Module not found"**
- Ensure all dependencies are in `requirements.txt`
- Check Python version matches `runtime.txt`

**Error: "Port binding failed"**
- Use `0.0.0.0:$PORT` not `localhost:5000`
- Render provides the PORT environment variable

### Manual Settings in Render Dashboard

Go to your service settings and verify:

1. **Build & Deploy**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Publish Directory**: **LEAVE BLANK** ← Important!

2. **Environment**
   - Python Version: 3.10.11 (from runtime.txt)

3. **Auto-Deploy**: Enabled

### Test Locally Before Deploying

```bash
# Install gunicorn
pip install gunicorn

# Test production server locally
gunicorn app:app --bind 0.0.0.0:5000

# Visit http://localhost:5000
```

### Post-Deployment

After successful deployment:
- Visit your Render URL (e.g., `https://scarif-ai-database-editor.onrender.com`)
- Check logs in Render dashboard for any errors
- Test database connections and AI providers
- Upload your database files via the UI

### Database Persistence

**Note**: Render's free tier has ephemeral storage. Uploaded databases will be lost on restart.

**Solutions**:
- Use external database (PostgreSQL, MySQL)
- Store databases in cloud storage (S3, Google Cloud Storage)
- Upgrade to Render's persistent storage plan
