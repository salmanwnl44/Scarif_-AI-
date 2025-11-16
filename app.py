"""Scarif - AI Database Editor - Flask Web UI with WebSocket Support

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

# Add current directory to Python path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model import SQLGenerator
from operations import SQLExecutor
from retrieval import DatabaseRetriever

# Load environment variables from current directory
current_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(current_dir, '.env'))

# Initialize Flask app
app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='gevent')

# Configuration - resolve path relative to current directory
db_path = os.path.join(current_dir, os.getenv("DATABASE_PATH", "db/example.db"))
use_context = os.getenv("USE_CONTEXT_RETRIEVAL", "true").lower() == "true"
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
                         test_mode=sql_generator.test_mode)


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
        limit = data.get('limit', None)
        offset = data.get('offset', 0)
        
        if not sql:
            return jsonify({'error': 'SQL is required'}), 400
        
        # Add LIMIT and OFFSET for pagination if not already present
        if limit is not None and 'LIMIT' not in sql.upper():
            sql = f"{sql} LIMIT {limit} OFFSET {offset}"
        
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
            column_count = len(schema) if schema else 0
            
            print(f"[DEBUG] Table {table}: {column_count} columns, schema: {schema[:2] if schema else 'None'}")
            
            stats['tables'].append({
                'name': table,
                'row_count': row_count,
                'column_count': column_count
            })
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/list-db-files', methods=['GET'])
def list_db_files():
    """List all .db files in the db folder."""
    try:
        db_folder = os.path.join(current_dir, 'db')
        
        if not os.path.exists(db_folder):
            return jsonify({
                'success': False,
                'error': 'Database folder not found'
            }), 404
        
        db_files = []
        
        # Scan the db folder for .db, .sqlite, .sqlite3 files
        for filename in os.listdir(db_folder):
            if filename.endswith(('.db', '.sqlite', '.sqlite3')):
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
                    
                    # Check if this is the currently active database
                    is_active = os.path.abspath(filepath) == os.path.abspath(db_path)
                    
                    db_files.append({
                        'name': filename,
                        'path': filepath,
                        'size': size_str,
                        'size_bytes': stat.st_size,
                        'modified': modified,
                        'is_active': is_active
                    })
        
        # Sort by name
        db_files.sort(key=lambda x: x['name'].lower())
        
        return jsonify({
            'success': True,
            'files': db_files,
            'count': len(db_files),
            'folder': db_folder
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/upload-db', methods=['POST'])
def upload_database():
    """Upload and switch to a database file."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided', 'success': False}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected', 'success': False}), 400
        
        if not file.filename.endswith(('.db', '.sqlite', '.sqlite3')):
            return jsonify({'error': 'Invalid file type. Only .db, .sqlite, .sqlite3 files are allowed', 'success': False}), 400
        
        # Save file to temp directory
        upload_dir = os.path.join(current_dir, 'db', 'temp')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Use original filename
        filepath = os.path.join(upload_dir, file.filename)
        file.save(filepath)
        
        # Verify it's a valid SQLite database
        test_executor = SQLExecutor(filepath)
        tables = test_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        test_executor.disconnect()
        
        # Switch to the new database
        global db_path
        old_db_path = db_path
        db_path = filepath
        
        # Close existing connections
        if 'sql_executor' in g:
            g.sql_executor.disconnect()
            g.pop('sql_executor')
        if 'db_retriever' in g:
            g.db_retriever.executor.disconnect()
            g.pop('db_retriever')
        
        print(f"[DB Switch] Changed from {old_db_path} to {filepath}")
        
        return jsonify({
            'success': True,
            'database': file.filename,
            'path': filepath,
            'tables': user_tables,
            'table_count': len(user_tables),
            'message': f'Switched to database: {file.filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/switch-db', methods=['POST'])
def switch_database():
    """Switch to an already uploaded database."""
    try:
        data = request.get_json()
        new_path = data.get('path', '')
        
        if not new_path or not os.path.exists(new_path):
            return jsonify({'error': 'Database file not found', 'success': False}), 400
        
        # Verify it's a valid SQLite database
        test_executor = SQLExecutor(new_path)
        tables = test_executor.get_tables()
        user_tables = [t for t in tables if t != 'sqlite_sequence']
        test_executor.disconnect()
        
        # Switch to the database
        global db_path
        old_db_path = db_path
        db_path = new_path
        
        # Close existing connections
        if 'sql_executor' in g:
            g.sql_executor.disconnect()
            g.pop('sql_executor')
        if 'db_retriever' in g:
            g.db_retriever.executor.disconnect()
            g.pop('db_retriever')
        
        print(f"[DB Switch] Changed from {old_db_path} to {new_path}")
        
        return jsonify({
            'success': True,
            'database': os.path.basename(new_path),
            'path': new_path,
            'tables': user_tables,
            'table_count': len(user_tables)
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/providers', methods=['GET'])
def get_providers():
    """Get list of available AI providers and current selection."""
    try:
        current_provider = os.getenv("AI_PROVIDER", "gemini").lower()
        
        providers = [
            {
                'id': 'gemini',
                'name': 'Google Gemini',
                'models': [
                    'gemini-2.5-flash',
                    'gemini-2.0-flash',
                    'gemini-1.5-pro'
                ],
                'is_active': current_provider == 'gemini'
            },
            {
                'id': 'groq',
                'name': 'Groq',
                'models': [
                    # Production Models (Primary)
                    'llama-3.3-70b-versatile',
                    'llama-3.1-8b-instant',
                    'meta-llama/llama-guard-4-12b',
                    'openai/gpt-oss-120b',
                    'openai/gpt-oss-20b',
                    
                    # Production Systems
                    'groq/compound',
                    'groq/compound-mini',
                    
                    # Preview Models (Latest)
                    'meta-llama/llama-4-maverick-17b-128e-instruct',
                    'meta-llama/llama-4-scout-17b-16e-instruct',
                    'moonshotai/kimi-k2-instruct-0905',
                    'openai/gpt-oss-safeguard-20b',
                    'qwen/qwen3-32b',
                    
                    # Other Production Models
                    'mixtral-8x7b-32768',
                    'gemma2-9b-it',
                    'gemma-7b-it'
                ],
                'is_active': current_provider == 'groq'
            }
        ]
        
        current_model = os.getenv(f"{current_provider.upper()}_MODEL", "")
        
        return jsonify({
            'success': True,
            'providers': providers,
            'current_provider': current_provider,
            'current_model': current_model
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/switch-provider', methods=['POST'])
def switch_provider():
    """Switch AI provider and model."""
    try:
        data = request.get_json()
        provider = data.get('provider', '').lower()
        model = data.get('model', '')
        
        if provider not in ['gemini', 'groq']:
            return jsonify({'error': 'Invalid provider. Must be "gemini" or "groq"', 'success': False}), 400
        
        # Update environment variables
        os.environ['AI_PROVIDER'] = provider
        if model:
            os.environ[f'{provider.upper()}_MODEL'] = model
        
        # Update .env file
        env_path = os.path.join(current_dir, '.env')
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                lines = f.readlines()
            
            # Update AI_PROVIDER line
            provider_updated = False
            model_updated = False
            model_key = f'{provider.upper()}_MODEL'
            
            for i, line in enumerate(lines):
                if line.startswith('AI_PROVIDER='):
                    lines[i] = f'AI_PROVIDER={provider}\n'
                    provider_updated = True
                elif model and line.startswith(f'{model_key}='):
                    lines[i] = f'{model_key}={model}\n'
                    model_updated = True
            
            # Add lines if not found
            if not provider_updated:
                lines.insert(0, f'AI_PROVIDER={provider}\n')
            if model and not model_updated:
                lines.append(f'{model_key}={model}\n')
            
            with open(env_path, 'w') as f:
                f.writelines(lines)
        
        # Reinitialize SQL generator with new provider
        global sql_generator
        sql_generator = SQLGenerator(provider=provider, model=model if model else None)
        
        return jsonify({
            'success': True,
            'provider': provider,
            'model': model if model else os.getenv(f'{provider.upper()}_MODEL'),
            'message': f'Switched to {provider.upper()} provider'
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
def handle_list_databases():
    """List all database files in the db folder with full details via WebSocket."""
    try:
        db_folder = os.path.join(current_dir, 'db')
        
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
                    
                    # Get full database details (tables, rows, columns)
                    tables_info = []
                    total_rows = 0
                    table_count = 0
                    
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
                        'tables_info': tables_info
                    })
        
        # Sort by modified date (newest first)
        databases.sort(key=lambda x: x['modified'], reverse=True)
        
        emit('database_list', {
            'success': True,
            'databases': databases,
            'current': db_path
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
    port = int(os.getenv('PORT', os.getenv('FLASK_PORT', 5000)))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    
    print("=" * 60)
    print("🏝️  Scarif - AI Database Editor with WebSocket")
    print("=" * 60)
    print(f"Database: {db_path}")
    print(f"Model: {sql_generator.model}")
    print(f"Test Mode: {sql_generator.test_mode}")
    print(f"Context Retrieval: {'Enabled' if use_context else 'Disabled'}")
    print(f"Server: http://0.0.0.0:{port}")
    print(f"WebSocket: Enabled (Real-time updates)")
    print(f"Environment: {'Production' if not debug else 'Development'}")
    print("=" * 60)
    
    socketio.run(app, host='0.0.0.0', port=port, debug=debug)
