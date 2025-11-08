# Web UI Documentation

## Overview

The **SQL AI Web Interface** provides a user-friendly browser-based interface for converting natural language to SQL and executing queries on your database.

## Features

✅ **Interactive Query Input** - Type questions in plain English  
✅ **Real-time SQL Generation** - Instant SQL code generation with AI  
✅ **Context-Aware** - Shows database structure and context used  
✅ **One-Click Execution** - Execute generated SQL directly from the UI  
✅ **Results Display** - Beautiful table view for query results  
✅ **Example Queries** - Pre-built examples to get started quickly  
✅ **Database Browser** - View all tables and their schemas  
✅ **Copy to Clipboard** - Easy SQL code copying  
✅ **Error Handling** - Clear error messages and validation  

## Quick Start

### 1. Install Dependencies

```powershell
pip install Flask
```

Or install all dependencies:
```powershell
pip install -r requirements.txt
```

### 2. Configure Environment

Ensure your `.env` file has the Flask settings:

```env
FLASK_PORT=5000
FLASK_DEBUG=true
FLASK_SECRET_KEY=your-secret-key
```

### 3. Start the Server

```powershell
python app.py
```

The server will start at: **http://localhost:5000**

### 4. Open in Browser

Navigate to http://localhost:5000 in your web browser.

## User Interface Guide

### Main Components

```
┌─────────────────────────────────────────────────────────┐
│              🤖 SQL AI Assistant                        │
│        Convert natural language to SQL                  │
├──────────────────────┬──────────────────────────────────┤
│  LEFT PANEL          │  RIGHT PANEL                     │
│                      │                                  │
│  💬 Query Input      │  📝 Generated SQL                │
│  ┌─────────────┐    │  ┌────────────────┐             │
│  │ Enter your  │    │  │ SELECT * FROM  │             │
│  │ question... │    │  │ users;         │             │
│  └─────────────┘    │  └────────────────┘             │
│                      │                                  │
│  [Generate] [Run]   │  📊 Results Table                │
│                      │  ┌──┬──────┬──────┐             │
│  💡 Examples         │  │id│ name │email │             │
│  📊 DB Info          │  ├──┼──────┼──────┤             │
│                      │  │1 │Alice │...   │             │
└──────────────────────┴──────────────────────────────────┘
```

### Left Panel: Input & Navigation

#### Query Input
- **Text Area**: Enter your natural language question
- **Generate SQL Button**: Converts your question to SQL
- **Execute SQL Button**: Runs the generated SQL
- **Clear Button**: Resets the form

#### Example Queries
Click any example to auto-fill the input:
- SELECT queries
- INSERT queries
- UPDATE queries
- CREATE queries

#### Database Info
View all tables with:
- Row counts
- Column counts
- Click to view schema

### Right Panel: Output & Results

#### Context Information (when enabled)
- **Intent**: Detected operation type (SELECT, INSERT, etc.)
- **Tables**: Tables mentioned in your query
- **Context JSON**: Path to saved context file

#### Generated SQL
- Syntax-highlighted SQL code
- Copy button for easy clipboard access
- Formatted for readability

#### Execution Results
- **Success Message**: Row counts and status
- **Results Table**: Data displayed in formatted table
- **Error Messages**: Clear error descriptions if something fails

## API Endpoints

The web UI uses these REST API endpoints:

### POST /api/generate
Generate SQL from natural language.

**Request:**
```json
{
  "query": "Show all users"
}
```

**Response:**
```json
{
  "success": true,
  "sql": "SELECT * FROM users;",
  "query": "Show all users",
  "context": {
    "intent": "SELECT",
    "mentioned_tables": ["users"],
    "tables_context": ["users"],
    "json_path": "./temp/context_*.json"
  },
  "timestamp": "2025-11-05T12:00:00"
}
```

### POST /api/execute
Execute SQL query on the database.

**Request:**
```json
{
  "sql": "SELECT * FROM users;"
}
```

**Response:**
```json
{
  "success": true,
  "sql": "SELECT * FROM users;",
  "rowcount": 2,
  "columns": ["id", "name", "email"],
  "rows": [
    {"id": 1, "name": "Alice", "email": "alice@example.com"},
    {"id": 2, "name": "Bob", "email": "bob@example.com"}
  ],
  "timestamp": "2025-11-05T12:00:00"
}
```

### GET /api/tables
Get list of all tables.

**Response:**
```json
{
  "success": true,
  "tables": ["users", "products", "orders"],
  "count": 3
}
```

### GET /api/table/{table_name}/schema
Get schema for a specific table.

**Response:**
```json
{
  "success": true,
  "table_name": "users",
  "schema": [
    {
      "name": "id",
      "type": "INTEGER",
      "notnull": 1,
      "pk": 1
    }
  ]
}
```

### GET /api/examples
Get example queries.

### GET /api/stats
Get database statistics.

## Usage Examples

### Example 1: Simple SELECT
1. Type: `"Show all users"`
2. Click **Generate SQL**
3. Review the generated SQL
4. Click **Execute SQL**
5. See results in table format

### Example 2: With Context
1. Type: `"Get orders with user names"`
2. System detects tables: `users`, `orders`
3. Extracts schemas and relationships
4. Generates JOIN query
5. Execute and view results

### Example 3: INSERT Query
1. Type: `"Add a new user named John with email john@example.com"`
2. System detects INSERT intent
3. Generates INSERT statement
4. Review before executing (modification query)
5. Execute to add data

## Keyboard Shortcuts

- **Ctrl + Enter**: Generate SQL from current input
- **Tab**: Navigate between fields
- **Escape**: Clear error messages

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_PORT` | Port to run server | 5000 |
| `FLASK_DEBUG` | Enable debug mode | true |
| `FLASK_SECRET_KEY` | Session secret key | dev-secret-key |
| `DATABASE_PATH` | SQLite database file | example.db |
| `USE_CONTEXT_RETRIEVAL` | Enable context extraction | true |

### Customization

#### Change Port
```env
FLASK_PORT=8080
```

#### Disable Debug Mode (Production)
```env
FLASK_DEBUG=false
```

#### Custom Database
```env
DATABASE_PATH=my_database.db
```

## Security Considerations

⚠️ **Important**: This is a development server. For production:

1. **Use Production WSGI Server**: Use Gunicorn, uWSGI, or similar
2. **Change Secret Key**: Set a strong `FLASK_SECRET_KEY`
3. **Add Authentication**: Implement user authentication
4. **Add SQL Validation**: Validate and sanitize SQL before execution
5. **Use HTTPS**: Enable SSL/TLS encryption
6. **Rate Limiting**: Prevent API abuse
7. **Input Sanitization**: Validate all user inputs

### Production Deployment Example

```powershell
# Install production server
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Troubleshooting

### Server Won't Start

**Issue**: Port already in use
```
OSError: [Errno 98] Address already in use
```

**Solution**: Change port in `.env` or kill process using port 5000
```powershell
# Find process using port 5000
netstat -ano | findstr :5000

# Kill process (replace PID)
taskkill /PID <PID> /F
```

### Can't Connect to Database

**Issue**: Database file not found
**Solution**: Check `DATABASE_PATH` in `.env` and ensure file exists

### Context Not Working

**Issue**: Retrieval layer not extracting context
**Solution**: 
- Check `USE_CONTEXT_RETRIEVAL=true` in `.env`
- Ensure database has tables
- Check temp directory permissions

### Styles Not Loading

**Issue**: CSS/JS files not found (404)
**Solution**: 
- Ensure `static/` and `templates/` folders exist
- Check file paths in `index.html`
- Clear browser cache

## Browser Compatibility

✅ Chrome/Edge (Recommended)  
✅ Firefox  
✅ Safari  
⚠️ IE11 (Limited support)

## Performance Tips

1. **Keep Database Small**: Large databases slow down context extraction
2. **Limit Row Counts**: Use LIMIT in queries for large tables
3. **Close Unused Connections**: Restart server periodically in dev mode
4. **Enable Caching**: Cache example queries and table info

## Advanced Usage

### Custom Styling

Edit `static/style.css` to customize colors and layout:

```css
:root {
    --primary-color: #your-color;
    --success-color: #your-color;
}
```

### Add Custom Routes

Add new endpoints in `app.py`:

```python
@app.route('/api/custom')
def custom_endpoint():
    return jsonify({'data': 'your data'})
```

### Extend JavaScript

Add custom functionality in `static/script.js`:

```javascript
function customFeature() {
    // Your code here
}
```

## Screenshots

### Main Interface
- Clean, modern design
- Two-panel layout
- Syntax-highlighted SQL
- Interactive examples

### Results Display
- Formatted tables
- Success/error indicators
- Row counts
- Timestamp tracking

## Next Steps

- Add user authentication
- Implement query history
- Add export to CSV/JSON
- Create saved queries feature
- Add database comparison tool
- Multi-database support

## Support

For issues or questions:
1. Check this documentation
2. Review error messages in browser console
3. Check Flask server logs
4. Verify `.env` configuration
