# Retrieval Layer Documentation

## Overview

The **Retrieval Layer** enriches natural language prompts with database context (schemas, tables, relationships) to improve SQL generation accuracy. It creates temporary JSON files containing structured database information that the AI can use to generate better SQL queries.

## Architecture

```
Natural Language Prompt
         ↓
DatabaseRetriever.create_context_json()
         ↓
{JSON with DB schemas, tables, relationships}
         ↓
Saved to temp/{context}.json
         ↓
SQLGenerator.generate_sql(prompt, context)
         ↓
Context-Aware SQL Query
```

## Key Components

### 1. DatabaseRetriever Class (`retrieval.py`)

Main class that extracts database context and creates enriched JSON.

#### Key Methods:

- **`create_context_json(prompt, include_all_tables)`**
  - Analyzes prompt and extracts relevant database context
  - Returns dictionary with schemas, tables, relationships
  
- **`save_context_to_json(context, filename)`**
  - Saves context to temporary JSON file
  - Returns filepath
  
- **`retrieve_and_save(prompt, include_all_tables)`**
  - Convenience method: creates and saves in one step
  - Returns (context_dict, json_filepath)
  
- **`format_context_for_prompt(context)`**
  - Formats context dictionary as string for AI prompts
  
- **`load_context_from_json(filepath)`**
  - Loads previously saved context from JSON

### 2. Context JSON Structure

```json
{
  "prompt": "User's natural language question",
  "intent": "SELECT|INSERT|UPDATE|DELETE|CREATE|etc.",
  "database": {
    "path": "example.db",
    "total_tables": 5,
    "all_tables": ["users", "products", "orders"]
  },
  "mentioned_tables": ["users", "orders"],
  "tables_context": [
    {
      "table_name": "users",
      "columns": [
        {
          "name": "id",
          "type": "INTEGER",
          "nullable": false,
          "default": null,
          "primary_key": true
        }
      ],
      "primary_keys": ["id"],
      "row_count": 42,
      "sample_data": [...],
      "foreign_keys": [...]
    }
  ],
  "metadata": {
    "timestamp": "20251105_120000",
    "context_completeness": "targeted|full"
  }
}
```

## Usage Examples

### Basic Usage

```python
from retrieval import DatabaseRetriever
from model import SQLGenerator

# Initialize
retriever = DatabaseRetriever("example.db")
generator = SQLGenerator()

# Create context and generate SQL
prompt = "Show all users with their orders"
context, json_path = retriever.retrieve_and_save(prompt)

# Use context for better SQL generation
context_str = retriever.format_context_for_prompt(context)
sql = generator.generate_sql(prompt, context_str)

print(f"Context saved to: {json_path}")
print(f"Generated SQL: {sql}")
```

### Programmatic Access

```python
from retrieval import DatabaseRetriever

retriever = DatabaseRetriever("example.db")

# Create context (in memory)
context = retriever.create_context_json("Show all products")

# Access context data
print(f"Intent: {context['intent']}")
print(f"Tables: {context['mentioned_tables']}")
print(f"Schema: {context['tables_context']}")

# Save manually
json_path = retriever.save_context_to_json(context, "my_context.json")
```

### Context-Aware SQL Generation

```python
from retrieval import DatabaseRetriever
from model import SQLGenerator
from operations import SQLExecutor

retriever = DatabaseRetriever("example.db")
generator = SQLGenerator()
executor = SQLExecutor("example.db")

# Natural language query
query = "Get total sales by category"

# Extract context
context, json_path = retriever.retrieve_and_save(query)

# Generate SQL with context
context_str = retriever.format_context_for_prompt(context)
sql = generator.generate_sql(query, context_str)

# Execute
result = executor.execute(sql)
print(result['rows'])
```

## Features

### 1. Intent Detection

Automatically detects query intent from natural language:
- **SELECT**: show, get, find, list, display
- **INSERT**: insert, add, create new
- **UPDATE**: update, change, modify
- **DELETE**: delete, remove
- **CREATE**: create table, new table
- **ALTER/DROP**: alter table, drop table

### 2. Table Extraction

Intelligently identifies tables mentioned in prompts:
- Direct mentions: "users table", "products"
- Singular/plural handling: "user" → "users"
- Context-aware: includes related tables via foreign keys

### 3. Schema Information

Extracts comprehensive schema details:
- Column names and types
- Primary keys
- Foreign key relationships
- Nullable constraints
- Default values
- Sample data (first 3 rows)
- Row counts

### 4. Temporary JSON Storage

Saves context to structured JSON files:
- Auto-generated filenames
- Timestamped for tracking
- Easy to inspect/debug
- Can be reused for similar queries

### 5. Cleanup Utilities

```python
retriever = DatabaseRetriever("example.db")

# Clean up old temp files (older than 60 minutes)
retriever.cleanup_temp_files(older_than_minutes=60)
```

## Configuration

Add to `.env`:

```env
# Enable/disable context retrieval
USE_CONTEXT_RETRIEVAL=true

# Temp directory for JSON files (optional)
TEMP_JSON_DIR=./temp
```

## Integration with main.py

The main application automatically uses context retrieval if enabled:

```bash
# Run with context retrieval (default)
python main.py

# Or disable by editing .env
# USE_CONTEXT_RETRIEVAL=false
```

## Benefits

### Without Context:
- AI has no knowledge of database structure
- May generate incorrect table/column names
- Limited understanding of relationships
- Generic SQL that may not work

### With Context:
- AI sees exact schema and column names
- Understands table relationships
- Uses actual data types
- Generates accurate, executable SQL
- Better handling of joins and foreign keys

## Performance Notes

- Context extraction is fast (< 100ms typically)
- JSON files are small (1-10 KB usually)
- Minimal overhead for improved accuracy
- Can be cached/reused for similar queries

## Advanced Usage

### Include All Tables

```python
# For complex queries, include all tables
context = retriever.create_context_json(
    "Complex multi-table query",
    include_all_tables=True
)
```

### Custom Context Processing

```python
context = retriever.create_context_json(prompt)

# Filter context
filtered_tables = [
    t for t in context['tables_context']
    if t['row_count'] > 0
]

# Modify and use
context['tables_context'] = filtered_tables
```

### Load Existing Context

```python
# Reuse previously saved context
context = retriever.load_context_from_json("./temp/context_xyz.json")
context_str = retriever.format_context_for_prompt(context)
sql = generator.generate_sql("Similar query", context_str)
```

## Debugging

Check generated JSON files in `./temp/` directory:

```bash
# View all context files
ls ./temp/

# Read a specific context
cat ./temp/context_Show_all_users_20251105_120000.json
```

## Limitations

1. **SQLite Specific**: Currently optimized for SQLite
2. **Word Limit**: Large schemas may hit word limits (increase `SQL_WORD_LIMIT`)
3. **Inference**: Table name extraction uses heuristics (may miss uncommon table names)
4. **Sample Data**: Only first 3 rows shown (configurable)

## Future Enhancements

- [ ] Support for PostgreSQL/MySQL schemas
- [ ] Semantic table matching (fuzzy matching)
- [ ] Context caching for repeated queries
- [ ] Schema relationship graphs
- [ ] Custom context filters
- [ ] Multi-database context merging
