# Quick Start Guide - SQL AI Assistant

Get up and running in 5 minutes!

## Step 1: Install Dependencies (1 minute)

```powershell
cd d:\Projects\sqlAi
pip install -r requirements.txt
```

This installs:
- `google-genai` - AI API client
- `python-dotenv` - Environment variables
- `Flask` - Web framework

## Step 2: Configure API Key (1 minute)

Edit `.env` file and add your GenAI API key:

```env
GENAI_API_KEY=your-api-key-here
```

Or use test mode (no API key needed):
```env
GENAI_API_KEY=YOUR_API_KEY_HERE
```

## Step 3: Start the Web Interface (30 seconds)

```powershell
python app.py
```

You should see:
```
============================================================
SQL AI Web Interface
============================================================
Database: example.db
Model: gemini-2.5-flash
Test Mode: False
Context Retrieval: Enabled
Server: http://localhost:5000
============================================================
```

## Step 4: Open in Browser (30 seconds)

Navigate to: **http://localhost:5000**

## Step 5: Try Your First Query (2 minutes)

### Example 1: Create a Table

1. In the text area, type:
   ```
   Create a users table with id, name, email, and created_at
   ```

2. Click **"✨ Generate SQL"**

3. Review the generated SQL:
   ```sql
   CREATE TABLE users (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
       name TEXT NOT NULL,
       email TEXT UNIQUE NOT NULL,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

4. Click **"▶️ Execute SQL"**

5. See success message!

### Example 2: Insert Data

1. Type:
   ```
   Insert a new user named Alice with email alice@example.com
   ```

2. Click **"Generate SQL"**

3. Click **"Execute SQL"**

### Example 3: Query Data

1. Type:
   ```
   Show all users
   ```

2. Click **"Generate SQL"**

3. Click **"Execute SQL"**

4. See your data in a beautiful table!

## That's It! 🎉

You now have a fully functional AI-powered SQL assistant!

## What's Next?

### Try More Examples

Click on the **"💡 Example Queries"** section in the left panel to see:
- SELECT queries
- INSERT queries
- UPDATE queries
- CREATE queries

### Explore Database Info

Click on **"📊 Database Info"** to:
- View all tables
- See row counts
- Check column counts
- Click tables to explore schemas

### Use Context-Aware Generation

The system automatically:
- Detects which tables you're asking about
- Extracts their schemas
- Shows you the context used
- Generates more accurate SQL

Check the **"🔍 Context Information"** box after generating SQL!

## Keyboard Shortcuts

- **Ctrl + Enter**: Generate SQL from current input
- **Escape**: Clear errors

## Tips & Tricks

### 1. Be Specific
✅ Good: "Show users with email addresses sorted by name"  
❌ Bad: "Show stuff"

### 2. Use Table Names
If you know the table names, mention them:
- "Show all users" ✅
- "Show all people" (if table is 'users') ⚠️

### 3. Review Before Executing
Always review generated SQL, especially for:
- INSERT
- UPDATE
- DELETE
- DROP

### 4. Check Context
Look at the context info to see:
- What tables were found
- What intent was detected
- What schemas were used

## Troubleshooting

### Can't Generate SQL?
- Check your API key in `.env`
- Or use test mode (limited functionality)
- Check internet connection

### Server Won't Start?
- Make sure port 5000 is free
- Or change `FLASK_PORT` in `.env`

### No Tables Showing?
- Create a table first using a CREATE query
- Check database file exists
- Refresh the browser

## Alternative: CLI Mode

Prefer command line? Use:

```powershell
python main.py
```

Follow the interactive menu!

## Alternative: Direct API

Want to integrate into your code?

```python
from model import SQLGenerator
from operations import SQLExecutor
from retrieval import DatabaseRetriever

# Initialize
retriever = DatabaseRetriever("example.db")
generator = SQLGenerator()
executor = SQLExecutor("example.db")

# Generate with context
context, _ = retriever.retrieve_and_save("Show all users")
context_str = retriever.format_context_for_prompt(context)
sql = generator.generate_sql("Show all users", context_str)

# Execute
result = executor.execute(sql)
print(result['rows'])
```

## Learn More

- **Web UI Guide**: [WEB_UI.md](WEB_UI.md)
- **Retrieval Layer**: [RETRIEVAL_LAYER.md](RETRIEVAL_LAYER.md)
- **Architecture**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Full README**: [README.md](README.md)

## Getting Help

1. Check documentation files
2. Review error messages
3. Check server logs in terminal
4. Verify `.env` configuration

---

**Enjoy using SQL AI Assistant!** 🚀
