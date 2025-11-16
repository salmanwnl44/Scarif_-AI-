# Web Application

This folder contains the Flask web application with WebSocket support.

## Files

- **app.py** - Main Flask application with WebSocket handlers
- **templates/** - HTML templates (Jinja2)
  - `index.html` - Main web interface
- **static/** - Static assets
  - `style.css` - Stylesheet with notification styles
  - `script.js` - Original REST API client (deprecated)
  - `script_websocket.js` - WebSocket client implementation
- **external_client_demo.html** - External WebSocket client demo

## Running the Server

From the project root:

```bash
cd web
python app.py
```

Or from the root directory:

```bash
python web/app.py
```

Server will start at: http://localhost:5000

## Features

- Real-time SQL generation via WebSocket
- Live database change notifications
- Multi-user collaboration
- REST API endpoints (backward compatible)
