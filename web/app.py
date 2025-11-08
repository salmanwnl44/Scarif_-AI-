"""Flask Web UI for SQL AI Assistant with WebSocket Support

A web-based interface for natural language to SQL conversion and execution.
Real-time updates via WebSockets.
"""
import os
import sys
import json
from datetime import datetime
from threading import Lock
from flask import Flask, render_template, request, jsonify, g
from flask_socketio import SocketIO, emit, join_room, leave_room
from dotenv import load_dotenv

# Add parent directory to Python path to import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model import SQLGenerator
from operations import SQLExecutor
from retrieval import DatabaseRetriever

# Load environment variables from parent directory
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(parent_dir, '.env'))

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Configuration - resolve path relative to parent directory
db_path = os.path.join(parent_dir, os.getenv("DATABASE_PATH", "db/example.db"))
use_context = os.getenv("USE_CONTEXT_RETRIEVAL", "true").lower() == "true"

# Initialize components (shared, thread-safe)
sql_generator = SQLGenerator()

# Thread-safe database access
db_lock = Lock()

def get_sql_executor():
    """Get or create SQL executor for current request."""
    if 'sql_executor' not in g:
        g.sql_executor = SQLExecutor(db_path)
    return g.sql_executor

def get_db_retriever():
    """Get or create database retriever for current request."""
    if use_context:
        if 'db_retriever' not in g:
            g.db_retriever = DatabaseRetriever(db_path)
        return g.db_retriever
    return None

@app.teardown_appcontext
def close_db_connections(error):
    """Close database connections at the end of request."""
    sql_executor = g.pop('sql_executor', None)
    if sql_executor:
        sql_executor.disconnect()
    
    db_retriever = g.pop('db_retriever', None)
    if db_retriever and hasattr(db_retriever, 'executor'):
        db_retriever.executor.disconnect()


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html', 
                         db_path=db_path,
                         use_context=use_context,
                         model=sql_generator.model,
                         provider=getattr(sql_generator, 'provider', 'genai'),
                         test_mode=sql_generator.test_mode)


@app.route('/api/set_model', methods=['POST'])
def set_model():
    """Set provider/model for the SQL generator at runtime."""
    try:
        data = request.get_json() or {}
        provider = (data.get('provider') or os.getenv('AI_PROVIDER') or 'genai').lower()
        model_name = data.get('model') or os.getenv('GENAI_MODEL')
        api_key = data.get('api_key')

        # Recreate the global sql_generator with new settings
        global sql_generator
        # If api_key not provided, constructor will pick from env vars
        sql_generator = SQLGenerator(api_key=api_key, model=model_name, provider=provider)

        return jsonify({
            'success': True,
            'provider': sql_generator.provider,
            'model': sql_generator.model,
            'test_mode': sql_generator.test_mode
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/groq_models', methods=['GET'])
def groq_models():
    """Return list of models available from Groq (OpenAI-compatible endpoint).

    Uses GROQ_API_KEY from environment (or will return an error explaining missing key).
    Optionally override base with GROQ_OPENAI_BASE (default: https://api.groq.com/openai/v1)
    """
    try:
        groq_api_key = os.getenv('GROQ_API_KEY')
        if not groq_api_key:
            return jsonify({'success': False, 'error': 'GROQ_API_KEY not set in server environment'}), 400

        groq_base = os.getenv('GROQ_OPENAI_BASE') or os.getenv('GROQ_API_BASE') or 'https://api.groq.com/openai/v1'
        url = f"{groq_base.rstrip('/')}/models"

        import requests
        headers = {'Authorization': f'Bearer {groq_api_key}'}
        resp = requests.get(url, headers=headers, timeout=15)

        if resp.status_code >= 400:
            return jsonify({'success': False, 'error': f'Groq models API error {resp.status_code}: {resp.text}'}), 502

        data = resp.json()
        # Expecting OpenAI-compatible response: {"data": [{"id": "..."}, ...]}
        models = []
        if isinstance(data, dict) and 'data' in data and isinstance(data['data'], list):
            for m in data['data']:
                mid = m.get('id') or m.get('model')
                if mid:
                    models.append(mid)
        else:
            # fallback: try to parse list of strings
            if isinstance(data, list):
                models = [str(x) for x in data]
            else:
                # best-effort: search for any 'id' keys
                def walk(obj):
                    out = []
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            if k == 'id' and isinstance(v, str):
                                out.append(v)
                            else:
                                out.extend(walk(v))
                    elif isinstance(obj, list):
                        for it in obj:
                            out.extend(walk(it))
                    return out
                models = walk(data)

        return jsonify({'success': True, 'models': models})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/genai_models', methods=['GET'])
def genai_models():
    """Return list of models available from GenAI (Google) client.

    Uses GENAI_API_KEY from the server environment or returns a helpful error.
    """
    try:
        genai_api_key = os.getenv('GENAI_API_KEY')
        if not genai_api_key:
            return jsonify({'success': False, 'error': 'GENAI_API_KEY not set in server environment'}), 400

        # Import here to avoid import issues if google-genai is not installed
        try:
            from google import genai as _genai
        except Exception as ie:
            return jsonify({'success': False, 'error': f'google-genai client not available: {ie}'}), 500

        client = _genai.Client(api_key=genai_api_key)

        # Try to list models; the exact client method may vary by SDK version.
        models = []
        try:
            # Common pattern: client.list_models() or client.models.list()
            if hasattr(client, 'list_models'):
                resp = client.list_models()
                # resp may be an iterable or contain .models
                if hasattr(resp, 'models'):
                    items = resp.models
                else:
                    items = resp
                for m in items:
                    mid = getattr(m, 'name', None) or getattr(m, 'id', None) or str(m)
                    if mid:
                        models.append(mid)
            elif hasattr(client, 'models') and hasattr(client.models, 'list'):
                resp = client.models.list()
                # resp.data or resp.models
                if isinstance(resp, dict) and 'data' in resp:
                    for m in resp['data']:
                        models.append(m.get('id') or m.get('name') or str(m))
                else:
                    for m in resp:
                        mid = getattr(m, 'name', None) or getattr(m, 'id', None) or str(m)
                        if mid:
                            models.append(mid)
            else:
                # Fallback: attempt to request an OpenAI-compatible models endpoint
                import requests
                base = os.getenv('GENAI_API_BASE', 'https://api.google.com')
                url = f"{base.rstrip('/')}/v1/models"
                r = requests.get(url, headers={'Authorization': f'Bearer {genai_api_key}'}, timeout=10)
                if r.status_code >= 400:
                    raise RuntimeError(f"Models API returned {r.status_code}: {r.text}")
                data = r.json()
                if isinstance(data, dict) and 'data' in data:
                    for m in data['data']:
                        models.append(m.get('id') or m.get('name') or str(m))
        except Exception as e:
            return jsonify({'success': False, 'error': f'Error listing GenAI models: {e}'}), 502

        return jsonify({'success': True, 'models': models})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/generate', methods=['POST'])
def generate_sql():
    """Generate SQL from natural language query."""
    try:
        data = request.get_json()
        nl_query = data.get('query', '').strip()
        
        if not nl_query:
            return jsonify({'error': 'Query is required'}), 400
        
        result = {
            'query': nl_query,
            'timestamp': datetime.now().isoformat()
        }
        
        # Extract context if enabled
        context_filepath = None
        db_retriever = get_db_retriever()
        if use_context and db_retriever:
            context, context_filepath = db_retriever.retrieve_and_save(nl_query)
            context_str = db_retriever.format_context_for_prompt(context)
            
            result['context'] = {
                'intent': context['intent'],
                'mentioned_tables': context['mentioned_tables'],
                'tables_context': [t['table_name'] for t in context['tables_context']]
            }
            
            # Generate SQL with context
            sql = sql_generator.generate_sql(nl_query, context_str)
            
            # Delete the context file after sending to AI
            db_retriever.delete_context_file(context_filepath)
        else:
            sql = sql_generator.generate_sql(nl_query)
            result['context'] = None
        
        result['sql'] = sql
        result['success'] = True
        
        return jsonify(result)
        
    except Exception as e:
        # Clean up context file if it exists
        if 'context_filepath' in locals() and context_filepath:
            try:
                db_retriever = get_db_retriever()
                if db_retriever:
                    db_retriever.delete_context_file(context_filepath)
            except:
                pass
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/execute', methods=['POST'])
def execute_sql():
    """Execute SQL query on the database."""
    try:
        data = request.get_json()
        sql = data.get('sql', '').strip()
        
        if not sql:
            return jsonify({'error': 'SQL is required'}), 400
        
        # Log the SQL being executed
        print(f"[DEBUG] Executing SQL: {sql}")
        
        # Execute SQL
        sql_executor = get_sql_executor()
        result = sql_executor.execute(sql)
        
        # Log the result
        print(f"[DEBUG] Execution result: {result}")
        
        if result['success']:
            # Format response
            response = {
                'success': True,
                'sql': sql,
                'rowcount': result['rowcount'],
                'message': result.get('message', ''),
                'timestamp': datetime.now().isoformat()
            }
            
            # Add rows if SELECT query
            if result['rows']:
                response['rows'] = result['rows']
                response['columns'] = [desc[0] for desc in result['description']] if result['description'] else []
            
            return jsonify(response)
        else:
            error_msg = result.get('error', 'Unknown error')
            print(f"[ERROR] SQL execution failed: {error_msg}")
            return jsonify({
                'success': False,
                'error': error_msg,
                'sql': sql
            }), 400
            
    except Exception as e:
        print(f"[ERROR] Exception during execution: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/tables', methods=['GET'])
def get_tables():
    """Get list of all tables in the database."""
    try:
        sql_executor = get_sql_executor()
        tables = sql_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        return jsonify({
            'success': True,
            'tables': user_tables,
            'count': len(user_tables)
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/table/<table_name>/schema', methods=['GET'])
def get_table_schema(table_name):
    """Get schema for a specific table."""
    try:
        sql_executor = get_sql_executor()
        schema = sql_executor.get_table_schema(table_name)
        
        if schema:
            return jsonify({
                'success': True,
                'table_name': table_name,
                'schema': schema
            })
        else:
            return jsonify({
                'success': False,
                'error': f"Table '{table_name}' not found"
            }), 404
            
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/examples', methods=['GET'])
def get_examples():
    """Get example queries."""
    examples = [
        {
            'category': 'SELECT Queries',
            'queries': [
                'Show all users',
                'Find products with price less than 100',
                'Get users with their email addresses',
                'List all tables in the database'
            ]
        },
        {
            'category': 'INSERT Queries',
            'queries': [
                'Insert a new user with name John and email john@example.com',
                'Add a product: Laptop, price 999, stock 10',
                'Create a new order for user 1 and product 2'
            ]
        },
        {
            'category': 'UPDATE Queries',
            'queries': [
                'Update user email to newemail@example.com where id is 1',
                'Change product price to 79.99 where name is Mouse',
                'Set stock to 0 for out of stock products'
            ]
        },
        {
            'category': 'CREATE Queries',
            'queries': [
                'Create a users table with id, name, email, created_at',
                'Create a products table with id, name, price, stock',
                'Create an orders table with id, user_id, product_id, quantity'
            ]
        }
    ]
    
    return jsonify({
        'success': True,
        'examples': examples
    })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get database statistics."""
    try:
        sql_executor = get_sql_executor()
        tables = sql_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        
        stats = {
            'database': db_path,
            'total_tables': len(user_tables),
            'tables': []
        }
        
        for table in user_tables:
            # Get row count
            count_result = sql_executor.execute(f"SELECT COUNT(*) as count FROM {table}")
            row_count = count_result['rows'][0]['count'] if count_result['success'] else 0
            
            # Get schema
            schema = sql_executor.get_table_schema(table)
            
            stats['tables'].append({
                'name': table,
                'row_count': row_count,
                'column_count': len(schema)
            })
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    print(f'[WebSocket] Client connected: {request.sid}')
    emit('connection_response', {'status': 'connected', 'message': 'Connected to SQL AI Server'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    print(f'[WebSocket] Client disconnected: {request.sid}')

@socketio.on('generate_sql')
def handle_generate_sql(data):
    """Generate SQL from natural language query via WebSocket."""
    try:
        query = data.get('query', '').strip()
        
        if not query:
            emit('error', {'message': 'Query cannot be empty'})
            return
        
        emit('status', {'message': 'Generating SQL...', 'stage': 'generation'})
        
        # Get context if enabled
        context = None
        context_filepath = None
        if use_context:
            db_retriever = get_db_retriever()
            if db_retriever:
                emit('status', {'message': 'Retrieving database context...', 'stage': 'context'})
                context_dict, context_filepath = db_retriever.retrieve_and_save(query)
                # Format context for prompt
                context = db_retriever.format_context_for_prompt(context_dict)
        
        # Generate SQL
        sql = sql_generator.generate_sql(query, context)
        
        # Delete the context file after sending to AI
        if context_filepath and use_context:
            db_retriever = get_db_retriever()
            if db_retriever:
                db_retriever.delete_context_file(context_filepath)
        
        emit('sql_generated', {
            'success': True,
            'query': query,
            'sql': sql,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        emit('error', {'message': str(e), 'stage': 'generation'})
        # Clean up context file if it exists
        if 'context_filepath' in locals() and context_filepath:
            try:
                db_retriever = get_db_retriever()
                if db_retriever:
                    db_retriever.delete_context_file(context_filepath)
            except:
                pass

@socketio.on('execute_sql')
def handle_execute_sql(data):
    """Execute SQL query via WebSocket."""
    try:
        sql = data.get('sql', '').strip()
        
        if not sql:
            emit('error', {'message': 'SQL cannot be empty'})
            return
        
        emit('status', {'message': 'Executing SQL...', 'stage': 'execution'})
        
        # Execute SQL
        sql_executor = get_sql_executor()
        result = sql_executor.execute(sql)
        
        emit('sql_executed', {
            'success': result['success'],
            'sql': sql,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
        # Broadcast database change to all connected clients
        if result['success'] and any(keyword in sql.upper() for keyword in ['INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER']):
            socketio.emit('database_changed', {
                'message': 'Database has been modified',
                'sql': sql,
                'timestamp': datetime.now().isoformat()
            })
        
    except Exception as e:
        emit('error', {'message': str(e), 'stage': 'execution'})

@socketio.on('get_tables')
def handle_get_tables():
    """Get list of tables via WebSocket."""
    try:
        sql_executor = get_sql_executor()
        tables = sql_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        
        emit('tables_list', {
            'success': True,
            'tables': user_tables,
            'count': len(user_tables)
        })
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('get_table_schema')
def handle_get_table_schema(data):
    """Get table schema via WebSocket."""
    try:
        table_name = data.get('table_name')
        sql_executor = get_sql_executor()
        schema = sql_executor.get_table_schema(table_name)
        
        emit('table_schema', {
            'success': True,
            'table_name': table_name,
            'schema': schema
        })
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('get_stats')
def handle_get_stats():
    """Get database statistics via WebSocket."""
    try:
        sql_executor = get_sql_executor()
        tables = sql_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        
        stats = {
            'database': db_path,
            'total_tables': len(user_tables),
            'tables': []
        }
        
        for table in user_tables:
            count_result = sql_executor.execute(f"SELECT COUNT(*) as count FROM {table}")
            row_count = count_result['rows'][0]['count'] if count_result['success'] else 0
            schema = sql_executor.get_table_schema(table)
            
            stats['tables'].append({
                'name': table,
                'row_count': row_count,
                'columns': len(schema) if schema else 0
            })
        
        emit('database_stats', {
            'success': True,
            'stats': stats
        })
    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('list_databases')
def handle_list_databases(data=None):
    """List all database files in the db folder with full details via WebSocket.
    
    If data['simulate'] is True, skip opening databases and just return file metadata.
    """
    try:
        simulate_mode = False
        if data and isinstance(data, dict):
            simulate_mode = data.get('simulate', False)
        
        db_folder = os.path.join(parent_dir, 'db')
        
        if not os.path.exists(db_folder):
            emit('database_list', {
                'success': False,
                'error': 'Database folder not found'
            })
            return
        
        databases = []
        for filename in os.listdir(db_folder):
            if filename.endswith('.db'):
                filepath = os.path.join(db_folder, filename)
                
                if os.path.isfile(filepath):
                    # Get file stats
                    stat = os.stat(filepath)
                    size_kb = stat.st_size / 1024
                    
                    # Format size
                    if size_kb < 1024:
                        size_str = f"{size_kb:.1f} KB"
                    else:
                        size_str = f"{size_kb / 1024:.1f} MB"
                    
                    # Format modified date
                    modified = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
                    
                    # Get full database details (tables, rows, columns) ONLY if not simulating
                    tables_info = []
                    total_rows = 0
                    table_count = 0
                    
                    if not simulate_mode:
                        try:
                            temp_executor = SQLExecutor(filepath)
                            tables = temp_executor.get_tables()
                            user_tables = [t for t in tables if t != 'sqlite_sequence']
                            table_count = len(user_tables)
                            
                            # Get details for each table
                            for table in user_tables:
                                try:
                                    count_result = temp_executor.execute(f"SELECT COUNT(*) as count FROM {table}")
                                    row_count = count_result['rows'][0]['count'] if count_result['success'] else 0
                                    total_rows += row_count
                                    
                                    schema = temp_executor.get_table_schema(table)
                                    column_count = len(schema) if schema else 0
                                    
                                    tables_info.append({
                                        'name': table,
                                        'row_count': row_count,
                                        'columns': column_count
                                    })
                                except Exception as table_error:
                                    print(f"Error reading table {table}: {table_error}")
                                    tables_info.append({
                                        'name': table,
                                        'row_count': 0,
                                        'columns': 0
                                    })
                            
                            temp_executor.disconnect()
                        except Exception as db_error:
                            print(f"Error accessing database {filename}: {db_error}")
                            table_count = 0
                            total_rows = 0
                    
                    databases.append({
                        'name': filename,
                        'path': filepath,
                        'size': size_str,
                        'modified': modified,
                        'tables': table_count,
                        'total_rows': total_rows,
                        'tables_info': tables_info,
                        'simulated': simulate_mode
                    })
        
        # Sort by modified date (newest first)
        databases.sort(key=lambda x: x['modified'], reverse=True)
        
        emit('database_list', {
            'success': True,
            'databases': databases,
            'current': db_path,
            'simulate_mode': simulate_mode
        })
    except Exception as e:
        emit('database_list', {
            'success': False,
            'error': str(e)
        })


@socketio.on('preview_database')
def handle_preview_database(data):
    """Preview tables in a database file via WebSocket."""
    try:
        db_file = data.get('path', '')
        
        if not db_file or not os.path.exists(db_file):
            emit('database_preview', {
                'success': False,
                'error': 'Database file not found'
            })
            return
        
        # Create temporary executor to preview database
        temp_executor = SQLExecutor(db_file)
        tables = temp_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        
        preview_tables = []
        total_rows = 0
        
        for table in user_tables:
            # Get row count
            count_result = temp_executor.execute(f"SELECT COUNT(*) as count FROM {table}")
            row_count = count_result['rows'][0]['count'] if count_result['success'] else 0
            total_rows += row_count
            
            # Get column count
            schema = temp_executor.get_table_schema(table)
            column_count = len(schema) if schema else 0
            
            preview_tables.append({
                'name': table,
                'row_count': row_count,
                'columns': column_count
            })
        
        temp_executor.disconnect()
        
        emit('database_preview', {
            'success': True,
            'database': os.path.basename(db_file),
            'tables': preview_tables,
            'total_rows': total_rows
        })
    except Exception as e:
        emit('database_preview', {
            'success': False,
            'error': str(e)
        })


@socketio.on('switch_database')
def handle_switch_database(data):
    """Switch to a different database file via WebSocket."""
    try:
        global db_path
        
        new_db_path = data.get('path', '')
        
        if not new_db_path or not os.path.exists(new_db_path):
            emit('database_switched', {
                'success': False,
                'error': 'Database file not found'
            })
            return
        
        # Close current connections
        sql_executor = g.pop('sql_executor', None)
        if sql_executor:
            sql_executor.disconnect()
        
        db_retriever = g.pop('db_retriever', None)
        if db_retriever and hasattr(db_retriever, 'executor'):
            db_retriever.executor.disconnect()
        
        # Update global database path
        db_path = new_db_path
        
        # Verify new database works
        test_executor = SQLExecutor(db_path)
        tables = test_executor.get_tables()
        test_executor.disconnect()
        
        # Notify all clients about database switch
        socketio.emit('database_switched', {
            'success': True,
            'database': os.path.basename(db_path),
            'path': db_path,
            'tables': len([t for t in tables if t != 'sqlite_sequence'])
        })
        
    except Exception as e:
        emit('database_switched', {
            'success': False,
            'error': str(e)
        })


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    
    print("=" * 60)
    print("SQL AI Web Interface with WebSocket")
    print("=" * 60)
    print(f"Database: {db_path}")
    print(f"Model: {sql_generator.model}")
    print(f"Test Mode: {sql_generator.test_mode}")
    print(f"Context Retrieval: {'Enabled' if use_context else 'Disabled'}")
    print(f"Server: http://localhost:{port}")
    print(f"WebSocket: Enabled (Real-time updates)")
    print("=" * 60)
    
    socketio.run(app, host='0.0.0.0', port=port, debug=debug)
