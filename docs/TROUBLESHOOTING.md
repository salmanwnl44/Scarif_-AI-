# Web UI Troubleshooting Guide

## Common Issues and Solutions

### Issue: 400 Error When Executing SQL

**Symptoms:**
- SQL generates successfully
- Clicking "Execute SQL" shows an error
- Browser console shows 400 status

**Debugging Steps:**

1. **Open Browser Developer Tools** (F12)
   - Go to Console tab
   - Look for `[DEBUG]` messages showing:
     - What SQL is being sent
     - Response status and data
     - Any error messages

2. **Check Server Logs**
   - Look at the terminal where Flask is running
   - Check for `[DEBUG]` and `[ERROR]` messages
   - Look for the actual SQL being executed

3. **Common Causes:**

   **a) Table doesn't exist:**
   ```
   Error: no such table: users
   ```
   **Solution:** Create the table first or run `setup_db.py`
   ```powershell
   python setup_db.py
   ```

   **b) SQL syntax error:**
   ```
   Error: near "FROM": syntax error
   ```
   **Solution:** Review the generated SQL, regenerate if needed

   **c) Empty database:**
   - Query works but returns no rows
   **Solution:** Insert test data using `setup_db.py`

4. **Test Directly:**
   ```powershell
   python debug_test.py
   ```
   This will show if the issue is in the web layer or database layer.

### Issue: SQL Not Generating

**Symptoms:**
- Click "Generate SQL" but nothing happens
- No SQL appears in the output area

**Solutions:**

1. **Check API Key:**
   - Verify `GENAI_API_KEY` in `.env`
   - Or set to `YOUR_API_KEY_HERE` for test mode

2. **Check Network:**
   - Open browser console (F12) → Network tab
   - Look for `/api/generate` request
   - Check response for errors

3. **Check Input:**
   - Ensure query text is not empty
   - Try a simple query: "Show all users"

### Issue: Context Not Showing

**Symptoms:**
- SQL generates but no context info appears
- Missing "🔍 Context Information" box

**Solutions:**

1. **Enable Context Retrieval:**
   ```env
   USE_CONTEXT_RETRIEVAL=true
   ```

2. **Check Tables Exist:**
   - Context only shows for existing tables
   - Run `setup_db.py` to create tables

3. **Check Mentioned Tables:**
   - Context shows only if tables are mentioned
   - Try: "Show all users" (mentions "users" table)

### Issue: Server Won't Start

**Symptoms:**
```
OSError: [Errno 98] Address already in use
```

**Solutions:**

1. **Kill existing process:**
   ```powershell
   # Find process on port 5000
   netstat -ano | findstr :5000
   
   # Kill it (replace <PID> with actual PID)
   taskkill /PID <PID> /F
   ```

2. **Use different port:**
   Edit `.env`:
   ```env
   FLASK_PORT=8080
   ```

### Issue: Styles Not Loading

**Symptoms:**
- Web page has no styling
- Plain text appearance
- 404 errors for CSS/JS in console

**Solutions:**

1. **Check File Structure:**
   ```
   sqlAi/
   ├── templates/
   │   └── index.html
   └── static/
       ├── style.css
       └── script.js
   ```

2. **Clear Browser Cache:**
   - Ctrl + Shift + R (hard refresh)
   - Or clear cache in settings

3. **Check Server Logs:**
   - Look for 404 errors for `/static/*` files
   - Ensure Flask is serving static files correctly

### Issue: Examples Not Loading

**Symptoms:**
- "Example Queries" section shows "Loading examples..."
- Never loads

**Solutions:**

1. **Check `/api/examples` endpoint:**
   - Open http://localhost:5000/api/examples
   - Should return JSON with examples

2. **Check Browser Console:**
   - Look for JavaScript errors
   - Check network requests

3. **Restart Server:**
   ```powershell
   # Stop server (Ctrl+C)
   # Start again
   python app.py
   ```

### Issue: Results Not Displaying

**Symptoms:**
- SQL executes successfully
- But no results shown in UI

**Solutions:**

1. **Check for Empty Results:**
   - Query might return 0 rows
   - Add test data: `python setup_db.py`

2. **Check Console:**
   - Look for JavaScript errors
   - Check `displayResults()` function

3. **Try Simple Query:**
   ```sql
   SELECT 1 as test
   ```

## Debug Mode Checklist

When troubleshooting, enable these debug features:

### 1. Browser Console (F12)
```javascript
// Shows:
- [DEBUG] messages from script.js
- Network requests
- JavaScript errors
```

### 2. Server Logs
```python
# app.py already has debug logging:
[DEBUG] Executing SQL: ...
[DEBUG] Execution result: ...
[ERROR] messages for failures
```

### 3. Test Scripts
```powershell
# Test SQL generation
python debug_test.py

# Setup test data
python setup_db.py

# Run full flow test
python test_flow.py
```

## Quick Fixes

### Reset Everything
```powershell
# 1. Stop server (Ctrl+C)

# 2. Delete database
Remove-Item example.db

# 3. Setup fresh database
python setup_db.py

# 4. Restart server
python app.py

# 5. Hard refresh browser (Ctrl+Shift+R)
```

### Verify Installation
```powershell
# Check all dependencies
pip list | findstr -i "flask genai dotenv"

# Should show:
# Flask                      3.x.x
# google-genai              0.x.x
# python-dotenv             1.x.x
```

### Test API Endpoints Manually

**1. Generate SQL:**
```powershell
curl -X POST http://localhost:5000/api/generate `
  -H "Content-Type: application/json" `
  -d '{"query": "Show all users"}'
```

**2. Execute SQL:**
```powershell
curl -X POST http://localhost:5000/api/execute `
  -H "Content-Type: application/json" `
  -d '{"sql": "SELECT * FROM users"}'
```

**3. Get Tables:**
```powershell
curl http://localhost:5000/api/tables
```

## Still Having Issues?

### Collect Debug Information

1. **Browser Console Output:**
   - F12 → Console tab
   - Copy all messages

2. **Server Logs:**
   - Copy terminal output
   - Include `[DEBUG]` and `[ERROR]` lines

3. **Configuration:**
   - Check `.env` file contents
   - Verify file structure

4. **Test Results:**
   ```powershell
   python debug_test.py > debug_output.txt
   ```

### Common Error Messages

| Error | Meaning | Solution |
|-------|---------|----------|
| "SQL is required" | Empty SQL sent | Check if SQL generated correctly |
| "no such table" | Table doesn't exist | Run `setup_db.py` |
| "syntax error" | Invalid SQL | Regenerate SQL |
| "Network error" | Server down | Check if Flask is running |
| "Failed to fetch" | CORS/Network | Check server address |

## Prevention Tips

1. **Always run setup_db.py first**
   - Ensures tables and data exist
   - Run after deleting database

2. **Check logs before reporting**
   - Browser console
   - Server terminal
   - Look for actual error messages

3. **Test with simple queries first**
   - "SELECT 1"
   - "Show all users"
   - Then try complex queries

4. **Keep server running in visible terminal**
   - Watch for errors in real-time
   - Don't hide or minimize

5. **Use debug mode**
   - Set `FLASK_DEBUG=true` in `.env`
   - Auto-reloads on code changes
   - Shows detailed errors
