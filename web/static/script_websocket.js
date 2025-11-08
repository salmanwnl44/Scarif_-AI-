// SQL AI Assistant - JavaScript with WebSocket Support

let socket;
let currentSQL = '';
let currentQuery = '';
let isConnected = false;
let currentDatabase = '';
let selectedDatabaseFile = null;
let availableDatabases = [];

// DOM Elements
const queryInput = document.getElementById('queryInput');
const generateBtn = document.getElementById('generateBtn');
const executeBtn = document.getElementById('executeBtn');
const clearBtn = document.getElementById('clearBtn');
const copySqlBtn = document.getElementById('copySqlBtn');
const sqlOutput = document.getElementById('sqlOutput');
const resultsSection = document.getElementById('resultsSection');
const resultsOutput = document.getElementById('resultsOutput');
const errorSection = document.getElementById('errorSection');
const errorOutput = document.getElementById('errorOutput');
const contextInfo = document.getElementById('contextInfo');
const loadingOverlay = document.getElementById('loadingOverlay');
const examplesContent = document.getElementById('examplesContent');
const dbInfoContent = document.getElementById('dbInfoContent');
const examplesToggle = document.getElementById('examplesToggle');
const dbInfoToggle = document.getElementById('dbInfoToggle');
const dbSelect = document.getElementById('dbSelect');
const refreshDbBtn = document.getElementById('refreshDbBtn');
const browseDbBtn = document.getElementById('browseDbBtn');
const dbBrowserModal = document.getElementById('dbBrowserModal');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initWebSocket();
    setupEventListeners();
    loadExamples();
    loadDatabaseList();
});

// Model/provider UI handlers
document.addEventListener('DOMContentLoaded', () => {
    const providerSelect = document.getElementById('providerSelect');
    const modelSelect = document.getElementById('modelSelect');
    const applyBtn = document.getElementById('applyModelBtn');

    if (!providerSelect || !modelSelect || !applyBtn) return;

    // When provider changes, adjust the model placeholder
    providerSelect.addEventListener('change', () => {
        const prov = providerSelect.value;
        // Set a sensible default model name based on provider
        if (prov === 'groq') {
            // fetch models from server
            modelSelect.innerHTML = '<option>Loading models...</option>';
            fetch('/api/groq_models')
                .then(r => r.json())
                .then(data => {
                    if (data.success && Array.isArray(data.models) && data.models.length > 0) {
                        modelSelect.innerHTML = '';
                        data.models.forEach(m => {
                            const opt = document.createElement('option');
                            opt.value = m;
                            opt.textContent = m;
                            modelSelect.appendChild(opt);
                        });
                    } else {
                        modelSelect.innerHTML = '<option value="groq-1">groq-1</option>';
                        console.warn('No models returned from /api/groq_models', data);
                    }
                })
                .catch(err => {
                    console.error('Failed to fetch Groq models:', err);
                    modelSelect.innerHTML = '<option value="groq-1">groq-1</option>';
                });
        } else if (prov === 'genai') {
            modelSelect.innerHTML = '<option>Loading models...</option>';
            fetch('/api/genai_models')
                .then(r => r.json())
                .then(data => {
                    if (data.success && Array.isArray(data.models) && data.models.length > 0) {
                        modelSelect.innerHTML = '';
                        data.models.forEach(m => {
                            const opt = document.createElement('option');
                            opt.value = m;
                            opt.textContent = m;
                            modelSelect.appendChild(opt);
                        });
                    } else {
                        modelSelect.innerHTML = '<option value="gemini-2.5-flash">gemini-2.5-flash</option>';
                        console.warn('No models returned from /api/genai_models', data);
                    }
                })
                .catch(err => {
                    console.error('Failed to fetch GenAI models:', err);
                    modelSelect.innerHTML = '<option value="gemini-2.5-flash">gemini-2.5-flash</option>';
                });
        } else {
            modelSelect.innerHTML = '<option value="gemini-2.5-flash">gemini-2.5-flash</option>';
        }
    });

    // Apply selection to server
    applyBtn.addEventListener('click', async () => {
        const provider = providerSelect.value;
        const model = modelSelect.value;

        try {
            const resp = await fetch('/api/set_model', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ provider: provider, model: model })
            });
            const data = await resp.json();
            if (data.success) {
                // Update model badge text
                const badge = document.querySelector('.config-info .badge:nth-child(2)');
                if (badge) badge.textContent = `🤖 Model: ${data.model}`;
                showNotification('Model/provider updated', 'success');
            } else {
                showError('Failed to update model: ' + (data.error || 'Unknown'));
            }
        } catch (err) {
            console.error('Failed to set model:', err);
            showError('Failed to update model');
        }
    });
});

// Initialize WebSocket connection
function initWebSocket() {
    console.log('[WebSocket] Connecting to server...');
    
    // Connect to Socket.IO server
    socket = io();
    
    // Connection events
    socket.on('connect', () => {
        console.log('[WebSocket] Connected to server');
        isConnected = true;
        showStatus('Connected to server', 'success');
        loadDatabaseInfo();
    });
    
    socket.on('disconnect', () => {
        console.log('[WebSocket] Disconnected from server');
        isConnected = false;
        showStatus('Disconnected from server', 'error');
    });
    
    socket.on('connection_response', (data) => {
        console.log('[WebSocket] Connection response:', data);
    });
    
    // SQL Generation events
    socket.on('status', (data) => {
        console.log('[WebSocket] Status:', data);
        showLoading(data.message);
    });
    
    socket.on('sql_generated', (data) => {
        console.log('[WebSocket] SQL Generated:', data);
        hideLoading();
        displayGeneratedSQL(data);
    });
    
    socket.on('sql_executed', (data) => {
        console.log('[WebSocket] SQL Executed:', data);
        hideLoading();
        displayExecutionResult(data);
    });
    
    // Database change notification (real-time updates)
    socket.on('database_changed', (data) => {
        console.log('[WebSocket] Database changed:', data);
        showNotification('Database updated! Changes detected.', 'info');
        
        // Refresh database info
        setTimeout(() => {
            loadDatabaseInfo();
        }, 500);
    });
    
    // Tables and Schema events
    socket.on('tables_list', (data) => {
        console.log('[WebSocket] Tables list:', data);
        displayTables(data);
    });
    
    socket.on('table_schema', (data) => {
        console.log('[WebSocket] Table schema:', data);
        displayTableSchema(data);
    });
    
    socket.on('database_stats', (data) => {
        console.log('[WebSocket] Database stats:', data);
        displayDatabaseStats(data);
    });
    
    // Error handling
    socket.on('error', (data) => {
        console.error('[WebSocket] Error:', data);
        hideLoading();
        showError(data.message || 'An error occurred');
    });
    
    socket.on('connect_error', (error) => {
        console.error('[WebSocket] Connection error:', error);
        showError('Failed to connect to server. Please check if the server is running.');
    });
    
    // Database management events
    socket.on('database_list', (data) => {
        if (data.success) {
            displayDatabaseList(data.databases);
            currentDatabase = data.current;
        } else {
            showError('Failed to load database list: ' + (data.error || 'Unknown error'));
        }
    });
    
    socket.on('database_preview', (data) => {
        if (data.success) {
            displayDatabasePreview(data);
        } else {
            showError('Failed to preview database: ' + (data.error || 'Unknown error'));
        }
    });
    
    socket.on('database_switched', (data) => {
        onDatabaseSwitched(data);
    });
}

// Event Listeners
function setupEventListeners() {
    generateBtn.addEventListener('click', generateSQL);
    executeBtn.addEventListener('click', executeSQL);
    clearBtn.addEventListener('click', clearAll);
    copySqlBtn.addEventListener('click', copySQL);
    
    // Enter to generate
    queryInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            generateSQL();
        }
    });
    
    // Toggle sections
    examplesToggle.addEventListener('click', () => toggleSection(examplesContent, examplesToggle));
    dbInfoToggle.addEventListener('click', () => toggleSection(dbInfoContent, dbInfoToggle));
    
    // Database browser events
    if (refreshDbBtn) {
        refreshDbBtn.addEventListener('click', refreshDatabaseList);
    }
    if (browseDbBtn) {
        browseDbBtn.addEventListener('click', openBrowserModal);
    }
    
    // Close modal on background click
    if (dbBrowserModal) {
        dbBrowserModal.addEventListener('click', (e) => {
            if (e.target === dbBrowserModal) {
                closeBrowserModal();
            }
        });
    }
}

// Generate SQL from natural language
function generateSQL() {
    const query = queryInput.value.trim();
    
    if (!query) {
        showError('Please enter a query');
        return;
    }
    
    if (!isConnected) {
        showError('Not connected to server');
        return;
    }
    
    currentQuery = query;
    hideError();
    hideResults();
    showLoading('Generating SQL...');
    
    // Emit generate_sql event via WebSocket
    socket.emit('generate_sql', { query: query });
}

// Execute SQL
function executeSQL() {
    if (!currentSQL) {
        showError('No SQL to execute. Generate SQL first.');
        return;
    }
    
    if (!isConnected) {
        showError('Not connected to server');
        return;
    }
    
    hideError();
    hideResults();
    showLoading('Executing SQL...');
    
    console.log('[DEBUG] Executing SQL:', currentSQL);
    
    // Emit execute_sql event via WebSocket
    socket.emit('execute_sql', { sql: currentSQL });
}

// Display generated SQL
function displayGeneratedSQL(data) {
    if (data.success) {
        currentSQL = data.sql;
        sqlOutput.textContent = data.sql;
        executeBtn.disabled = false;
        copySqlBtn.disabled = false;
        
        // Show context info if available
        if (data.context) {
            contextInfo.style.display = 'block';
            contextInfo.querySelector('.context-details').textContent = 
                `Context: ${JSON.stringify(data.context, null, 2)}`;
        }
    } else {
        showError(data.error || 'Failed to generate SQL');
    }
}

// Display execution result
function displayExecutionResult(data) {
    if (data.success && data.result.success) {
        const result = data.result;
        
        // Display results
        resultsSection.style.display = 'block';
        
        if (result.rows && result.rows.length > 0) {
            // Tabular data
            const table = createResultTable(result);
            resultsOutput.innerHTML = table;
        } else {
            // Non-SELECT query
            resultsOutput.innerHTML = `
                <div class="success-message">
                    <i class="fas fa-check-circle"></i>
                    <span>Query executed successfully!</span>
                    <p>Rows affected: ${result.rows_affected || 0}</p>
                </div>
            `;
        }
    } else {
        showError(data.result?.error || data.error || 'Failed to execute SQL');
    }
}

// Create result table
function createResultTable(result) {
    if (!result.rows || result.rows.length === 0) {
        return '<p class="no-data">No data returned</p>';
    }
    
    const columns = result.columns || Object.keys(result.rows[0]);
    
    let html = '<div class="table-container"><table class="result-table">';
    
    // Header
    html += '<thead><tr>';
    columns.forEach(col => {
        html += `<th>${escapeHtml(col)}</th>`;
    });
    html += '</tr></thead>';
    
    // Body
    html += '<tbody>';
    result.rows.forEach(row => {
        html += '<tr>';
        columns.forEach(col => {
            const value = row[col];
            html += `<td>${escapeHtml(String(value !== null && value !== undefined ? value : 'NULL'))}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody>';
    
    html += '</table></div>';
    html += `<div class="result-count">Total rows: ${result.rows.length}</div>`;
    
    return html;
}

// Load database info
function loadDatabaseInfo() {
    if (!isConnected) return;
    
    // Request database stats via WebSocket
    socket.emit('get_stats');
}

// Display database stats
function displayDatabaseStats(data) {
    if (!data.success) return;
    
    const stats = data.stats;
    let html = `
        <div class="db-info-item">
            <strong>Database:</strong> ${escapeHtml(stats.database)}
        </div>
        <div class="db-info-item">
            <strong>Total Tables:</strong> ${stats.total_tables}
        </div>
    `;
    
    if (stats.tables && stats.tables.length > 0) {
        html += '<div class="db-tables"><strong>Tables:</strong><ul>';
        stats.tables.forEach(table => {
            html += `
                <li>
                    <strong>${escapeHtml(table.name)}</strong> 
                    (${table.row_count} rows, ${table.columns} columns)
                </li>
            `;
        });
        html += '</ul></div>';
    }
    
    dbInfoContent.innerHTML = html;
}

// Load examples (from REST API for now)
function loadExamples() {
    fetch('/api/examples')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayExamples(data.examples);
            }
        })
        .catch(error => {
            console.error('Error loading examples:', error);
        });
}

// Display examples
function displayExamples(examples) {
    let html = '';
    
    examples.forEach(category => {
        html += `<div class="example-category">
            <h4>${escapeHtml(category.category)}</h4>
            <ul class="examples-list">`;
        
        category.queries.forEach(query => {
            html += `
                <li class="example-item" onclick="useExample('${escapeHtml(query).replace(/'/g, "\\'")}')">
                    <div class="example-query">${escapeHtml(query)}</div>
                </li>
            `;
        });
        
        html += '</ul></div>';
    });
    
    examplesContent.innerHTML = html;
}

// Use example query
function useExample(query) {
    queryInput.value = query;
    queryInput.focus();
}

// Display tables
function displayTables(data) {
    if (!data.success) return;
    
    console.log('Tables:', data.tables);
}

// Display table schema
function displayTableSchema(data) {
    if (!data.success) return;
    
    console.log('Schema for', data.table_name, ':', data.schema);
}

// Show notification (for real-time updates)
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <i class="fas fa-info-circle"></i>
        <span>${escapeHtml(message)}</span>
    `;
    
    document.body.appendChild(notification);
    
    // Animate in
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    // Remove after 5 seconds
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 5000);
}

// Show status message
function showStatus(message, type = 'info') {
    console.log(`[Status] ${message}`);
    showNotification(message, type);
}

// Show loading overlay
function showLoading(message = 'Processing...') {
    loadingOverlay.style.display = 'flex';
    loadingOverlay.querySelector('.loading-text').textContent = message;
}

// Hide loading overlay
function hideLoading() {
    loadingOverlay.style.display = 'none';
}

// Show error
function showError(message) {
    errorSection.style.display = 'block';
    errorOutput.textContent = message;
}

// Hide error
function hideError() {
    errorSection.style.display = 'none';
    errorOutput.textContent = '';
}

// Hide results
function hideResults() {
    resultsSection.style.display = 'none';
    resultsOutput.innerHTML = '';
}

// Copy SQL to clipboard
function copySQL() {
    if (!currentSQL) return;
    
    navigator.clipboard.writeText(currentSQL).then(() => {
        showNotification('SQL copied to clipboard!', 'success');
    }).catch(err => {
        console.error('Failed to copy:', err);
        showError('Failed to copy SQL');
    });
}

// Clear all
function clearAll() {
    queryInput.value = '';
    currentSQL = '';
    currentQuery = '';
    sqlOutput.textContent = '';
    executeBtn.disabled = true;
    copySqlBtn.disabled = true;
    hideError();
    hideResults();
    contextInfo.style.display = 'none';
}

// Toggle collapsible sections
function toggleSection(content, icon) {
    const isHidden = content.style.display === 'none';
    content.style.display = isHidden ? 'block' : 'none';
    icon.classList.toggle('fa-chevron-down', !isHidden);
    icon.classList.toggle('fa-chevron-up', isHidden);
}

// Database Browser Functions
function loadDatabaseList() {
    if (!isConnected) return;
    
    const simulateMode = document.getElementById('simulateModeCheckbox')?.checked || false;
    socket.emit('list_databases', { simulate: simulateMode });
}

function refreshDatabaseList() {
    loadDatabaseList();
}

function openBrowserModal() {
    dbBrowserModal.style.display = 'flex';
    
    // Show loading state
    const fileList = document.getElementById('fileList');
    const previewContent = document.getElementById('previewContent');
    fileList.innerHTML = '<div class="loading">🔄 Loading all databases...</div>';
    previewContent.innerHTML = '<p class="text-muted">Loading database information...</p>';
    
    refreshDatabaseList();
}

function closeBrowserModal() {
    dbBrowserModal.style.display = 'none';
    selectedDatabaseFile = null;
}

function displayDatabaseList(databases) {
    availableDatabases = databases;
    const fileList = document.getElementById('fileList');
    
    if (!databases || databases.length === 0) {
        fileList.innerHTML = '<div class="no-files">No database files found</div>';
        document.getElementById('previewContent').innerHTML = '<p class="text-muted">No databases available</p>';
        return;
    }
    
    fileList.innerHTML = ''; // Clear existing content
    
    databases.forEach((db, index) => {
        const isSelected = selectedDatabaseFile === db.path;
        const fileItem = document.createElement('div');
        fileItem.className = `file-item ${isSelected ? 'selected' : ''}`;
        
        // Show simulated badge if database was not opened
        const simulatedBadge = db.simulated ? '<span style="color:#ff9800;font-size:0.85em;">[simulate]</span> ' : '';
        
        fileItem.innerHTML = `
            <div class="file-icon">🗄️</div>
            <div class="file-info">
                <div class="file-name">${simulatedBadge}${escapeHtml(db.name)}</div>
                <div class="file-meta">
                    <span class="file-size">${db.size}</span>
                    <span class="file-date">${db.modified}</span>
                    <span class="file-tables">${db.tables} tables, ${db.total_rows || 0} rows</span>
                </div>
            </div>
        `;
        
        // Add click event with database details
        fileItem.addEventListener('click', () => {
            selectDatabaseFile(db.path, fileItem);
            // Display preview immediately using cached data
            displayDatabasePreview({
                success: true,
                database: db.name,
                tables: db.tables_info || [],
                total_rows: db.total_rows || 0,
                simulated: db.simulated
            });
        });
        
        fileList.appendChild(fileItem);
        
        // Auto-select and preview first database
        if (index === 0) {
            selectedDatabaseFile = db.path;
            fileItem.classList.add('selected');
            document.getElementById('selectDbBtn').disabled = false;
            
            // Display preview for first database
            displayDatabasePreview({
                success: true,
                database: db.name,
                tables: db.tables_info || [],
                total_rows: db.total_rows || 0,
                simulated: db.simulated
            });
        }
    });
}

function selectDatabaseFile(dbPath, element) {
    selectedDatabaseFile = dbPath;
    
    // Update UI - remove selected class from all items
    const fileItems = document.querySelectorAll('.file-item');
    fileItems.forEach(item => {
        item.classList.remove('selected');
    });
    
    // Add selected class to clicked item
    if (element) {
        element.classList.add('selected');
    }
    
    // Enable select button
    const selectBtn = document.getElementById('selectDbBtn');
    if (selectBtn) {
        selectBtn.disabled = false;
    }
}

function displayDatabasePreview(preview) {
    const previewContent = document.getElementById('previewContent');
    
    if (!preview) {
        previewContent.innerHTML = '<p class="text-muted">No preview available</p>';
        return;
    }
    
    if (preview.simulated) {
        previewContent.innerHTML = `
            <div class="preview-info">
                <strong>Database:</strong> ${escapeHtml(preview.database)}<br>
                <em style="color:#ff9800;">Simulate mode: Database not opened</em><br>
                <p class="text-muted">Uncheck "Simulate" and refresh to see table details.</p>
            </div>
        `;
        return;
    }
    
    if (!preview.tables || preview.tables.length === 0) {
        previewContent.innerHTML = '<p class="text-muted">No tables found in database</p>';
        return;
    }
    
    let html = `
        <div class="preview-info">
            <strong>Database:</strong> ${escapeHtml(preview.database)}<br>
            <strong>Total Tables:</strong> ${preview.tables.length}<br>
            <strong>Total Rows:</strong> ${preview.total_rows}
        </div>
        <hr>
        <ul class="preview-table-list">
    `;
    
    preview.tables.forEach(table => {
        html += `
            <li class="preview-table-item">
                <div class="preview-table-name">📋 ${escapeHtml(table.name)}</div>
                <div class="preview-table-info">
                    ${table.row_count} rows, ${table.columns} columns
                </div>
            </li>
        `;
    });
    
    html += '</ul>';
    previewContent.innerHTML = html;
}

function selectDatabase() {
    if (!selectedDatabaseFile) return;
    
    if (isConnected) {
        socket.emit('switch_database', { path: selectedDatabaseFile });
    }
}

// Database change confirmation
function onDatabaseSwitched(data) {
    if (data.success) {
        currentDatabase = data.database;
        
        // Update UI - update database info section
        const dbInfoSection = document.querySelector('.db-info-content');
        if (dbInfoSection) {
            const dbPathElem = dbInfoSection.querySelector('p');
            if (dbPathElem) {
                dbPathElem.innerHTML = `<strong>Database:</strong> ${escapeHtml(data.path || data.database)}`;
            }
        }
        
        // Close modal
        closeBrowserModal();
        
        // Show success notification
        showNotification(`✓ Switched to database: ${data.database}`, 'success');
        
        // Refresh database info
        loadDatabaseInfo();
    } else {
        showError(`Failed to switch database: ${data.error}`);
    }
}

// Show notification message
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : '#2196F3'};
        color: white;
        border-radius: 4px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        z-index: 10000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
