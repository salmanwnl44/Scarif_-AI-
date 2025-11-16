# SQL AI Architecture

## Complete System Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER INPUT                                   │
│             "Show all users with orders"                         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              RETRIEVAL LAYER (retrieval.py)                      │
│                  DatabaseRetriever                               │
├─────────────────────────────────────────────────────────────────┤
│  1. Detect Intent: SELECT                                        │
│  2. Extract Tables: users, orders                                │
│  3. Get Schemas:                                                 │
│     - users: id, name, email, created_at                         │
│     - orders: id, user_id, product_id, quantity, order_date      │
│  4. Get Foreign Keys: orders.user_id → users.id                  │
│  5. Get Sample Data (first 3 rows)                               │
│  6. Create JSON Context                                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              TEMP JSON STORAGE (./temp/)                         │
│     context_Show_all_users_with_orders_20251105.json             │
├─────────────────────────────────────────────────────────────────┤
│  {                                                               │
│    "prompt": "Show all users with orders",                       │
│    "intent": "SELECT",                                           │
│    "mentioned_tables": ["users", "orders"],                      │
│    "tables_context": [                                           │
│      { "table_name": "users", "columns": [...], ... },           │
│      { "table_name": "orders", "columns": [...], ... }           │
│    ]                                                             │
│  }                                                               │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              SQL GENERATOR (model.py)                            │
│                  SQLGenerator                                    │
├─────────────────────────────────────────────────────────────────┤
│  AI Prompt:                                                      │
│    "You are a SQL generator for SQLite..."                       │
│    DATABASE CONTEXT:                                             │
│      Available Tables: users, orders                             │
│      Table: users                                                │
│        - id: INTEGER [PK]                                        │
│        - name: TEXT                                              │
│        - email: TEXT                                             │
│      Table: orders                                               │
│        - id: INTEGER [PK]                                        │
│        - user_id: INTEGER [FK→users.id]                          │
│    User request: Show all users with orders                      │
│                                                                  │
│  GenAI API → Generates SQL                                       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  GENERATED SQL                                   │
│  SELECT u.id, u.name, u.email, o.id as order_id,                │
│         o.order_date                                             │
│  FROM users u                                                    │
│  INNER JOIN orders o ON u.id = o.user_id;                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              SQL EXECUTOR (operations.py)                        │
│                  SQLExecutor                                     │
├─────────────────────────────────────────────────────────────────┤
│  1. Execute SQL on SQLite database                               │
│  2. Fetch results                                                │
│  3. Format as dictionaries                                       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                     RESULTS                                      │
│  [                                                               │
│    {"id": 1, "name": "Alice", "email": "...",                    │
│     "order_id": 101, "order_date": "..."},                       │
│    {"id": 2, "name": "Bob", "email": "...",                      │
│     "order_id": 102, "order_date": "..."}                        │
│  ]                                                               │
└─────────────────────────────────────────────────────────────────┘
```

## Class Relationships

```
┌──────────────────────┐
│  DatabaseRetriever   │
│   (retrieval.py)     │
├──────────────────────┤
│ + create_context     │◄──────┐
│ + save_to_json       │       │
│ + format_for_prompt  │       │
└──────────┬───────────┘       │
           │                   │
           │ provides          │
           │ context           │
           ▼                   │
┌──────────────────────┐       │
│   SQLGenerator       │       │
│    (model.py)        │       │
├──────────────────────┤       │
│ + generate_sql()     │       │
│   with context       │       │
└──────────┬───────────┘       │
           │                   │
           │ generates         │
           │ SQL               │
           ▼                   │
┌──────────────────────┐       │
│   SQLExecutor        │       │
│  (operations.py)     │───────┘
├──────────────────────┤  uses for
│ + execute()          │  schema info
│ + get_tables()       │
│ + get_table_schema() │
└──────────────────────┘
```

## Data Flow with Context

**Without Context:**
```
User Prompt → SQLGenerator → Generic SQL (may be wrong)
```

**With Context (Retrieval Layer):**
```
User Prompt
    ↓
DatabaseRetriever
    ↓ (extracts schemas, tables, relationships)
Context JSON
    ↓ (enriched prompt)
SQLGenerator
    ↓ (accurate SQL using actual table/column names)
SQL Executor
    ↓
Results ✓
```

## Key Benefits of Retrieval Layer

1. **Accuracy**: AI knows exact table and column names
2. **Relationships**: Understands foreign keys for JOINs
3. **Data Types**: Uses correct SQLite types
4. **Debugging**: JSON files show what context AI received
5. **Reusability**: Can load and reuse contexts
6. **Intent Detection**: Knows if query is SELECT vs INSERT etc.

## Example: Context Impact

### Without Context:
```
Prompt: "Show user orders"
Generated: SELECT * FROM user_orders;  ❌ Wrong table name!
```

### With Context:
```
Prompt: "Show user orders"
Context: Tables=[users, orders], FK: orders.user_id→users.id
Generated: SELECT u.name, o.id, o.order_date
          FROM users u
          JOIN orders o ON u.id = o.user_id;  ✓ Correct!
```

## File Organization

```
sqlAi/
├── Core Classes
│   ├── model.py          (SQL Generation)
│   ├── operations.py     (SQL Execution)
│   └── retrieval.py      (Context Extraction)
│
├── Applications
│   ├── main.py           (Interactive CLI)
│   ├── demo_retrieval.py (Retrieval Demo)
│   └── test_flow.py      (Automated Tests)
│
├── Configuration
│   ├── .env              (API keys, settings)
│   └── requirements.txt  (Dependencies)
│
├── Output
│   ├── temp/             (Context JSON files)
│   └── *.db              (SQLite databases)
│
└── Documentation
    ├── README.md         (Main docs)
    ├── RETRIEVAL_LAYER.md (Retrieval details)
    └── ARCHITECTURE.md   (This file)
```
