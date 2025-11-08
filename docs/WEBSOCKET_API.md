# WebSocket API Documentation

## Overview

The SQL AI Assistant now supports **real-time WebSocket communication** for instant updates and notifications when database changes occur. This allows multiple users to see changes reflected immediately across all connected clients.

## Features

✅ **Real-time SQL Generation** - Generate SQL instantly without page refresh  
✅ **Real-time SQL Execution** - Execute SQL and see results immediately  
✅ **Live Database Updates** - All clients get notified when data changes  
✅ **Connection Status** - See connection status with the server  
✅ **Error Handling** - Real-time error notifications  
✅ **Status Updates** - Progress indicators during operations

## WebSocket Connection

The client automatically connects to the WebSocket server when the page loads:

```javascript
// Connection is established automatically
socket = io();

// Connection events
socket.on('connect', () => {
    console.log('Connected to server');
});

socket.on('disconnect', () => {
    console.log('Disconnected from server');
});
```

## WebSocket Events

### Client → Server Events

#### 1. Generate SQL
```javascript
socket.emit('generate_sql', {
    query: 'Show all users'
});
```

**Response:** `sql_generated` event with SQL code

---

#### 2. Execute SQL
```javascript
socket.emit('execute_sql', {
    sql: 'SELECT * FROM users'
});
```

**Response:** `sql_executed` event with results

---

#### 3. Get Tables
```javascript
socket.emit('get_tables');
```

**Response:** `tables_list` event with table names

---

#### 4. Get Table Schema
```javascript
socket.emit('get_table_schema', {
    table_name: 'users'
});
```

**Response:** `table_schema` event with column details

---

#### 5. Get Database Stats
```javascript
socket.emit('get_stats');
```

**Response:** `database_stats` event with statistics

---

### Server → Client Events

#### 1. Connection Response
```javascript
socket.on('connection_response', (data) => {
    // data.status = 'connected'
    // data.message = 'Connected to SQL AI Server'
});
```

---

#### 2. Status Updates
```javascript
socket.on('status', (data) => {
    // data.message = 'Generating SQL...'
    // data.stage = 'generation' or 'execution' or 'context'
});
```

---

#### 3. SQL Generated
```javascript
socket.on('sql_generated', (data) => {
    // data.success = true
    // data.query = 'Show all users'
    // data.sql = 'SELECT * FROM users'
    // data.timestamp = '2025-11-05T13:30:00'
});
```

---

#### 4. SQL Executed
```javascript
socket.on('sql_executed', (data) => {
    // data.success = true
    // data.sql = 'SELECT * FROM users'
    // data.result = { success: true, rows: [...], rowcount: 3 }
    // data.timestamp = '2025-11-05T13:30:00'
});
```

---

#### 5. Database Changed (Broadcast) 🔥
```javascript
socket.on('database_changed', (data) => {
    // data.message = 'Database has been modified'
    // data.sql = 'INSERT INTO users ...'
    // data.timestamp = '2025-11-05T13:30:00'
    
    // This event is broadcast to ALL connected clients
    // when INSERT, UPDATE, DELETE, CREATE, DROP, or ALTER is executed
});
```

---

#### 6. Tables List
```javascript
socket.on('tables_list', (data) => {
    // data.success = true
    // data.tables = ['users', 'products', 'employees']
    // data.count = 3
});
```

---

#### 7. Table Schema
```javascript
socket.on('table_schema', (data) => {
    // data.success = true
    // data.table_name = 'users'
    // data.schema = [{ column_name, data_type, ... }]
});
```

---

#### 8. Database Stats
```javascript
socket.on('database_stats', (data) => {
    // data.success = true
    // data.stats = {
    //     database: 'example.db',
    //     total_tables: 3,
    //     tables: [{ name, row_count, columns }]
    // }
});
```

---

#### 9. Error
```javascript
socket.on('error', (data) => {
    // data.message = 'Error description'
    // data.stage = 'generation' or 'execution' (optional)
});
```

---

## Real-Time Notifications

### Database Change Detection

When any client executes a data-modifying SQL statement (INSERT, UPDATE, DELETE, CREATE, DROP, ALTER), all connected clients receive a `database_changed` event:

```javascript
socket.on('database_changed', (data) => {
    // Show notification to user
    showNotification('Database updated! Changes detected.', 'info');
    
    // Refresh database info
    socket.emit('get_stats');
});
```

This allows all users to stay synchronized with the latest database state.

---

## Usage Example

### Frontend (HTML + JavaScript)

```html
<!DOCTYPE html>
<html>
<head>
    <title>SQL AI WebSocket Demo</title>
</head>
<body>
    <input type="text" id="query" placeholder="Enter natural language query">
    <button onclick="generateSQL()">Generate SQL</button>
    <button onclick="executeSQL()">Execute SQL</button>
    <div id="result"></div>

    <!-- Socket.IO Client -->
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script>
        let socket = io();
        let currentSQL = '';

        socket.on('connect', () => {
            console.log('Connected!');
        });

        socket.on('sql_generated', (data) => {
            currentSQL = data.sql;
            document.getElementById('result').textContent = data.sql;
        });

        socket.on('sql_executed', (data) => {
            console.log('Results:', data.result);
        });

        socket.on('database_changed', (data) => {
            alert('Database changed: ' + data.message);
        });

        function generateSQL() {
            const query = document.getElementById('query').value;
            socket.emit('generate_sql', { query });
        }

        function executeSQL() {
            socket.emit('execute_sql', { sql: currentSQL });
        }
    </script>
</body>
</html>
```

---

## Technical Details

### Server Configuration

- **Framework:** Flask + Flask-SocketIO
- **Async Mode:** eventlet
- **CORS:** Enabled for all origins (`cors_allowed_origins="*"`)
- **Thread Safety:** Each WebSocket connection gets its own database executor

### Dependencies

```txt
Flask>=3.0.0
Flask-SocketIO>=5.3.0
python-socketio>=5.9.0
eventlet>=0.33.0
```

### Installation

```bash
pip install Flask-SocketIO python-socketio eventlet
```

---

## Benefits

1. **No Polling Required** - Real-time updates without constant HTTP requests
2. **Instant Feedback** - See results immediately without page refresh
3. **Multi-User Sync** - All users see database changes instantly
4. **Reduced Server Load** - Persistent connections instead of many HTTP requests
5. **Better UX** - Smooth, responsive interface with live updates

---

## Migration from REST API

If you're upgrading from the REST API version:

### Before (REST API)
```javascript
fetch('/api/generate', {
    method: 'POST',
    body: JSON.stringify({ query: 'Show all users' })
})
.then(response => response.json())
.then(data => console.log(data));
```

### After (WebSocket)
```javascript
socket.emit('generate_sql', { query: 'Show all users' });

socket.on('sql_generated', (data) => {
    console.log(data);
});
```

---

## Troubleshooting

### Connection Issues

If WebSocket connection fails:

1. **Check Server is Running:**
   ```bash
   python app.py
   # Should show: WebSocket: Enabled (Real-time updates)
   ```

2. **Check Browser Console:**
   ```javascript
   socket.on('connect_error', (error) => {
       console.error('Connection error:', error);
   });
   ```

3. **Verify Socket.IO CDN:**
   ```html
   <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
   ```

### Event Not Received

- Check event name spelling (case-sensitive)
- Verify you're listening before emitting
- Check browser console for errors

---

## Security Considerations

⚠️ **Production Deployment:**

1. **CORS Configuration:**
   ```python
   socketio = SocketIO(app, cors_allowed_origins=['https://yourdomain.com'])
   ```

2. **Authentication:** Add authentication middleware for WebSocket connections

3. **Rate Limiting:** Implement rate limiting for WebSocket events

4. **SQL Injection:** Current implementation uses parameterized queries (safe)

---

## API Call from External Website

To use this WebSocket API from an external website:

```html
<!DOCTYPE html>
<html>
<head>
    <title>External SQL AI Client</title>
</head>
<body>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script>
        // Connect to your SQL AI server
        const socket = io('http://localhost:5000');

        socket.on('connect', () => {
            console.log('Connected to SQL AI Server');
            
            // Generate SQL
            socket.emit('generate_sql', {
                query: 'Show me all products under $100'
            });
        });

        socket.on('sql_generated', (data) => {
            console.log('Generated SQL:', data.sql);
            
            // Execute the generated SQL
            socket.emit('execute_sql', { sql: data.sql });
        });

        socket.on('sql_executed', (data) => {
            console.log('Results:', data.result.rows);
        });

        // Listen for database changes from other users
        socket.on('database_changed', (data) => {
            console.log('Database changed!', data);
            // Refresh your UI
        });
    </script>
</body>
</html>
```

---

## Conclusion

The WebSocket API provides a modern, real-time interface for the SQL AI Assistant. Changes are reflected instantly across all connected clients, creating a collaborative and responsive user experience.

For questions or issues, check the browser console and server logs for detailed error messages.

**Server URL:** http://localhost:5000  
**WebSocket Endpoint:** `ws://localhost:5000/socket.io/`
