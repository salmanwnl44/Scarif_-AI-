# 🤖 SQL AI Assistant

> **Transform natural language into SQL queries with AI**  
> A powerful web-based tool that converts plain English questions into SQL and executes them instantly — powered by Google GenAI and Groq AI.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-orange.svg)](https://socket.io/)

---

[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-orange.svg)](https://socket.io/)

---

## 🎯 Key Features

- **🧠 AI-Powered SQL Generation**: Convert natural language to SQL using Google GenAI or Groq AI
- **🔌 Real-Time WebSocket Updates**: Live notifications when database changes occur
- **🌐 Beautiful Web Interface**: Modern, responsive UI with dark mode support
- **🎯 Context-Aware Intelligence**: Automatic schema detection for accurate SQL generation
- **⚡ Multiple AI Providers**: Switch between GenAI and Groq seamlessly
- **📊 Database Browser**: Visual database exploration with simulate mode for fast folder scanning
- **🔄 Live Model Selection**: Dynamic model dropdown with all available models from your provider
- **💾 SQLite Integration**: Full SQLite support with query execution and result visualization
- **🚀 Zero-Config Testing**: Test mode with simulated responses (no API key needed)

## 📸 Screenshots

*Coming soon - add your screenshots here*

## 🏗️ Architecture

**Modular OOP Design:**
- `SQLGenerator`: AI-powered natural language to SQL conversion
- `SQLExecutor`: Safe SQL execution on SQLite databases
- `DatabaseRetriever`: Intelligent schema extraction and context building
- `Flask + SocketIO`: Real-time web interface with WebSocket support

**Technology Stack:**
- **Backend**: Python 3.10+, Flask, Flask-SocketIO
- **Frontend**: HTML5, CSS3, Vanilla JavaScript, Socket.IO
- **Database**: SQLite
- **AI Providers**: Google GenAI, Groq AI
- **WebSocket**: Real-time bidirectional communication

Natural language to SQL query generation and execution using GenAI API and SQLite.

## Features

- **🔌 WebSocket Real-Time Communication**: Live updates and notifications across all connected clients
- **🌐 Web Interface**: Beautiful browser-based UI with real-time SQL generation and execution
- **🔔 Live Database Change Notifications**: See when others modify the database instantly
- **Natural Language Processing**: Convert plain English questions to SQL queries
- **Context-Aware Generation**: Retrieval layer extracts database schemas for better SQL accuracy
- **OOP Architecture**: Modular classes (`SQLGenerator`, `SQLExecutor`, `DatabaseRetriever`) that can be imported anywhere
- **Automatic Context Extraction**: Analyzes database structure and creates enriched JSON context
- **SQL-Only Responses**: AI returns only SQL code without explanations
- **Word Limit Control**: Configurable output length
- **SQLite Operations**: Execute queries, view tables, inspect schemas
- **Interactive CLI**: User-friendly command-line interface
- **Temporary JSON Storage**: Saves database context as structured JSON for debugging and reuse
- **REST API + WebSocket API**: Full-featured API endpoints for integration

## Project Structure

```
d:\Projects\sqlAi\
├── .env                    # Environment variables (API keys, config)
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── main.py                 # Interactive CLI application
├── model.py                # SQLGenerator class (natural language → SQL)
├── operations.py           # SQLExecutor class (SQL execution on SQLite)
├── retrieval.py            # DatabaseRetriever class (context extraction)
│
├── web/                    # Web application folder
│   ├── app.py              # Flask app with WebSocket support
│   ├── templates/          # HTML templates
│   │   └── index.html      # Main web interface
│   ├── static/             # Static files (CSS, JS)
│   │   ├── style.css       # Web UI styling
│   │   ├── script.js       # REST API client
│   │   └── script_websocket.js  # WebSocket client
│   ├── external_client_demo.html  # External client demo
│   └── README.md           # Web app documentation
│
├── db/                     # Database folder
│   ├── example.db          # Main SQLite database
│   ├── demo_context.db     # Demo database
│   ├── test_example.db     # Test database
│   ├── temp/               # Temporary JSON context files
│   └── README.md           # Database documentation
│
├── test/                   # Test & demo scripts
│   ├── test_flow.py        # Automated test suite
│   ├── debug_test.py       # Debug utilities
│   ├── demo_retrieval.py   # Retrieval layer demo
│   ├── example_usage.py    # Usage examples
│   ├── setup_db.py         # Database setup script
│   └── README.md           # Test documentation
│
└── docs/                   # Documentation folder
    ├── ARCHITECTURE.md     # System architecture
    ├── QUICK_START.md      # Quick start guide
    ├── RETRIEVAL_LAYER.md  # Retrieval layer docs
    ├── TROUBLESHOOTING.md  # Troubleshooting guide
    ├── WEBSOCKET_API.md    # WebSocket API reference
    ├── WEBSOCKET_IMPLEMENTATION.md  # WebSocket details
    ├── WEBSOCKET_README.md # WebSocket overview
    ├── WEB_UI.md           # Web interface docs
    └── README.md           # Documentation index
```

## Setup

### 1. Install Dependencies

```powershell
pip install -r requirements.txt
```

Or manually:
```powershell
pip install google-genai python-dotenv
```

### 2. Configure Environment

Edit `.env` file:
```env
# Provider selection: 'genai' (default) or 'groq'
AI_PROVIDER=genai

# GenAI (Google) settings (used when AI_PROVIDER=genai)
GENAI_API_KEY=your-genai-api-key-here
GENAI_MODEL=gemini-2.5-flash

# Groq settings (used when AI_PROVIDER=groq)
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=groq-1

SQL_WORD_LIMIT=100
DATABASE_PATH=example.db
USE_CONTEXT_RETRIEVAL=true
```

If you plan to use Groq, see the Groq quickstart with examples and troubleshooting:

- docs/GROQ_QUICKSTART.md


### 3. Run the Application

```powershell
# Option 1: Web UI (Recommended)
python web/app.py
# Then open http://localhost:5000 in your browser

# Option 2: Interactive CLI
python main.py

# Option 3: Run the retrieval demo
python test/demo_retrieval.py

# Option 4: Run tests
python test/test_flow.py
```

## Usage Examples

### Web Interface (Recommended)

```powershell
python web/app.py
```

Then open **http://localhost:5000** in your browser and:
1. Type your question in plain English
2. Click "Generate SQL" to see the SQL code
3. Review the generated SQL
4. Click "Execute SQL" to run it
5. View results in a formatted table
6. **Real-time updates**: See notifications when database changes occur from other clients!

**See [WEB_UI.md](WEB_UI.md) for detailed web interface documentation.**  
**See [WEBSOCKET_README.md](WEBSOCKET_README.md) for WebSocket features and real-time updates.**

### Interactive CLI Mode

```powershell
python main.py
```

Then follow the prompts:
- Option 1: Enter natural language queries like:
  - "Create a users table with id, name, email, and created_at"
  - "Insert a user named John with email john@example.com"
  - "Show all users"
  - "Update user email where name is John"

### Programmatic Usage

```python
from dotenv import load_dotenv
from model import SQLGenerator
from operations import SQLExecutor

load_dotenv()

# Generate SQL from natural language
generator = SQLGenerator()
sql = generator.generate_sql("Show all users")

# Execute SQL
executor = SQLExecutor("example.db")
result = executor.execute(sql)

if result['success']:
    for row in result['rows']:
        print(row)
```

## Classes

### `SQLGenerator` (model.py)

Convert natural language to SQL queries with optional context.

**Methods:**
- `__init__(api_key, model, word_limit)` - Initialize generator
- `generate_sql(natural_language_query, context)` - Generate SQL from text with optional context
- `generate_sql_with_context_dict(query, context_dict)` - Generate using context dictionary

**Example:**
```python
from model import SQLGenerator

gen = SQLGenerator()
sql = gen.generate_sql("Create a products table")
print(sql)
```

### `SQLExecutor` (operations.py)

Execute SQL queries on SQLite database.

**Methods:**
- `__init__(db_path)` - Initialize with database path
- `execute(sql, params)` - Execute single SQL statement
- `execute_script(sql_script)` - Execute multiple statements
- `get_tables()` - List all tables
- `get_table_schema(table_name)` - Get table schema

**Example:**
```python
from operations import SQLExecutor

executor = SQLExecutor("example.db")
result = executor.execute("SELECT * FROM users")
print(result['rows'])
```

### `DatabaseRetriever` (retrieval.py)

Extract database context and create enriched JSON for better SQL generation.

**Methods:**
- `__init__(db_path, temp_json_dir)` - Initialize retriever
- `create_context_json(prompt, include_all_tables)` - Create context from prompt
- `save_context_to_json(context, filename)` - Save context to JSON file
- `retrieve_and_save(prompt, include_all_tables)` - Create and save in one step
- `format_context_for_prompt(context)` - Format context for AI prompt
- `load_context_from_json(filepath)` - Load saved context

**Example:**
```python
from retrieval import DatabaseRetriever
from model import SQLGenerator

retriever = DatabaseRetriever("example.db")
generator = SQLGenerator()

# Extract context and generate SQL
context, json_path = retriever.retrieve_and_save("Show all users")
context_str = retriever.format_context_for_prompt(context)
sql = generator.generate_sql("Show all users", context_str)

print(f"Context saved to: {json_path}")
print(f"Generated SQL: {sql}")
```

## Configuration

All settings are in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `GENAI_API_KEY` | GenAI API key | Required |
| `GENAI_MODEL` | Model name | gemini-2.5-flash |
| `SQL_WORD_LIMIT` | Max words in SQL output | 100 |
| `DATABASE_PATH` | SQLite database file | example.db |
| `USE_CONTEXT_RETRIEVAL` | Enable context extraction | true |
| `FLASK_PORT` | Web UI port | 5000 |
| `FLASK_DEBUG` | Enable debug mode | true |

Additional provider-related variables:

| `AI_PROVIDER` | Which provider to use (`genai` or `groq`) | genai |
| `GROQ_API_KEY` | Groq API key (when `AI_PROVIDER=groq`) | Required for Groq |
| `GROQ_MODEL` | Groq model name (when `AI_PROVIDER=groq`) | groq-1 |

## Test Mode

If `GENAI_API_KEY` is not set or equals `"YOUR_API_KEY_HERE"`, the system runs in test mode with simulated responses (no API calls).

## Retrieval Layer

The **retrieval layer** is a key feature that dramatically improves SQL generation accuracy:

1. **Analyzes natural language prompts** to detect intent (SELECT, INSERT, etc.)
2. **Extracts mentioned tables** from the prompt (with singular/plural handling)
3. **Retrieves schema information**: columns, types, keys, relationships
4. **Includes sample data** to help AI understand data patterns
5. **Saves context as JSON** in `./temp/` for debugging and reuse
6. **Enriches AI prompts** with database context for better SQL

**See [RETRIEVAL_LAYER.md](RETRIEVAL_LAYER.md) for detailed documentation.**

### Example Context Flow:

```
Prompt: "Show all users with their orders"
         ↓
Retrieval Layer extracts:
  - Intent: SELECT
  - Tables: users, orders
  - Schemas: columns, types, primary keys
  - Relationships: foreign keys
  - Sample data
         ↓
Saved to: ./temp/context_Show_all_users_with_their_orders_20251105_120000.json
         ↓
AI generates accurate SQL using context:
  SELECT u.name, u.email, o.id, o.order_date
  FROM users u
  LEFT JOIN orders o ON u.id = o.user_id;
```

## Notes

- The system is optimized for SQLite syntax
- Word limit may truncate complex queries; increase `SQL_WORD_LIMIT` if needed
- Always review generated SQL before execution
- Context retrieval adds ~50-100ms but significantly improves accuracy
- Temp JSON files can be inspected in `./temp/` directory
- For production use, consider implementing query validation and sandboxing
