# Auto-Delete JSON Context Files

## Feature Overview

The system now automatically deletes temporary JSON context files after they are sent to the AI for SQL generation. This keeps the `db/temp/` folder clean and prevents accumulation of unnecessary files.

## How It Works

### 1. Context Generation Flow

```
User Query → Extract Context → Create JSON → Send to AI → Delete JSON ✓
```

### 2. Automatic Cleanup

Every time a context JSON file is created and used:

1. **Create**: JSON file is generated with database context
2. **Use**: Context is formatted and sent to AI
3. **Delete**: JSON file is immediately deleted after use

### 3. Error Handling

If an error occurs during SQL generation, the cleanup still happens:
- Try-except blocks ensure deletion even on failure
- No orphaned JSON files left behind

## Implementation Details

### New Methods in `retrieval.py`

#### `delete_context_file(filepath)`
```python
def delete_context_file(self, filepath: str) -> bool:
    """Delete a specific context JSON file.
    
    Returns:
        True if file was deleted, False otherwise
    """
```

Deletes a single JSON file and logs the action.

#### Updated `cleanup_temp_files(older_than_minutes)`
```python
def cleanup_temp_files(self, older_than_minutes: int = 60):
    """Clean up old temporary JSON files."""
```

Enhanced to use the new `delete_context_file()` method and log the number of deleted files.

### Updated Files

1. **retrieval.py**
   - Added `delete_context_file()` method
   - Enhanced `cleanup_temp_files()` with better logging

2. **web/app.py**
   - Updated `generate_sql()` REST endpoint
   - Updated `handle_generate_sql()` WebSocket handler
   - Added cleanup in error handlers

3. **main.py**
   - Updated CLI to delete context files after AI processing
   - Added error handler cleanup

## Usage Examples

### Web Interface (Automatic)

When you generate SQL in the web UI:

```
1. Type: "Show all users"
2. Click "Generate SQL"
   → Context JSON created: context_Show_all_users_20251105_140532.json
   → Context sent to AI
   → JSON file deleted ✓
3. SQL generated successfully
```

**No manual cleanup needed!**

### CLI Application (Automatic)

```bash
python main.py

> Enter your question: Show all products
[1/3] Extracting database context...
  ✓ Context extracted (Intent: SELECT)
  ✓ Relevant tables: products
[Cleanup] Deleted context file: context_Show_all_products_20251105_140612.json

[2/3] Generating SQL from your question...
[Generated SQL]
  SELECT * FROM products
```

### Manual Cleanup (If Needed)

You can still manually clean up old files:

```python
from retrieval import DatabaseRetriever

retriever = DatabaseRetriever("db/example.db")

# Delete files older than 60 minutes (default)
retriever.cleanup_temp_files()

# Delete files older than 5 minutes
retriever.cleanup_temp_files(older_than_minutes=5)
```

## Benefits

### 1. Clean Filesystem
- No accumulation of temporary files
- `db/temp/` folder stays organized
- Easy to manage and monitor

### 2. Privacy
- Sensitive database schema information doesn't persist
- Context files are ephemeral
- Reduced data exposure risk

### 3. Performance
- Less disk space usage
- Faster directory listings
- No need for manual cleanup

### 4. Automatic
- Works in web interface
- Works in CLI
- Works with WebSocket API
- No user action required

## Logging

Every deletion is logged for transparency:

```
[Cleanup] Deleted context file: context_Show_all_users_20251105_140532.json
[Cleanup] Deleted 3 old context files
```

Check your console/terminal to see cleanup messages.

## Configuration

No configuration needed! The feature is enabled by default.

However, you can customize the temp directory location:

```python
# Default location
retriever = DatabaseRetriever("db/example.db", temp_json_dir="db/temp")

# Custom location
retriever = DatabaseRetriever("db/example.db", temp_json_dir="/custom/path")
```

## Error Handling

### Scenario 1: SQL Generation Fails
```
Create JSON → Send to AI → Error occurs → JSON still deleted ✓
```

### Scenario 2: Network Error
```
Create JSON → Network error → Exception caught → JSON deleted ✓
```

### Scenario 3: File Already Deleted
```
Try to delete → File not found → Log message → Continue ✓
```

## Backward Compatibility

✅ All existing functionality preserved  
✅ Old temp files can still be manually cleaned  
✅ Manual cleanup methods still available  
✅ No breaking changes  

## Testing

To verify it's working:

1. **Before generating SQL:**
   ```bash
   dir db\temp
   # Count files
   ```

2. **Generate SQL** (via web or CLI)

3. **After generating SQL:**
   ```bash
   dir db\temp
   # File count should be the same or less
   ```

4. **Check logs** for cleanup messages:
   ```
   [Cleanup] Deleted context file: context_...json
   ```

## Summary

✅ **Automatic**: No manual intervention required  
✅ **Comprehensive**: Works everywhere (Web, CLI, WebSocket)  
✅ **Safe**: Error handling ensures cleanup always happens  
✅ **Logged**: Transparent with cleanup messages  
✅ **Efficient**: Immediate deletion after use  

Your SQL AI Assistant now maintains a clean, organized filesystem while protecting sensitive context information! 🎉
