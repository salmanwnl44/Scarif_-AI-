// Scarif - AI Database Editor - JavaScript

let currentSQL = '';
let currentQuery = '';

// DOM references will be assigned after DOM is ready (some pages use different layout)
let queryInput, generateBtn, executeBtn, clearBtn, copySqlBtn, sqlOutput;
let resultsSection, resultsOutput, errorSection, errorOutput, contextInfo, loadingOverlay;
let examplesContent, dbInfoContent, examplesToggle, dbInfoToggle;
let sqlEditor, resultsPanel, assistantInput, assistantSend, assistantPane;
let hideSchemaBtn, hideAssistantBtn;
let loadedDatabases = [];
let activeDatabase = null;
let dbContextMenu, dbFileInput;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // assign elements if present
    queryInput = document.getElementById('queryInput');
    generateBtn = document.getElementById('generateBtn');
    executeBtn = document.getElementById('executeBtn');
    clearBtn = document.getElementById('clearBtn');
    copySqlBtn = document.getElementById('copySqlBtn');
    sqlOutput = document.getElementById('sqlOutput');
    resultsSection = document.getElementById('resultsSection');
    resultsOutput = document.getElementById('resultsOutput');
    errorSection = document.getElementById('errorSection');
    errorOutput = document.getElementById('errorOutput');
    contextInfo = document.getElementById('contextInfo');
    loadingOverlay = document.getElementById('loadingOverlay');
    examplesContent = document.getElementById('examplesContent');
    dbInfoContent = document.getElementById('dbInfoContent');
    examplesToggle = document.getElementById('examplesToggle');
    dbInfoToggle = document.getElementById('dbInfoToggle');
    
    // New layout elements
    sqlEditor = document.getElementById('sqlEditor');
    resultsPanel = document.getElementById('resultsPanel');
    assistantInput = document.getElementById('assistantInput');
    assistantSend = document.getElementById('assistantSend');
    assistantPane = document.getElementById('assistantPane');
    hideSchemaBtn = document.getElementById('hideSchemaBtn');
    hideAssistantBtn = document.getElementById('hideAssistantBtn');
    
    // DB file management elements
    dbContextMenu = document.getElementById('dbContextMenu');
    dbFileInput = document.getElementById('dbFileInput');

    loadExamples();
    loadAvailableDatabases();
    setupEventListeners();
    setupDbFileManagement();
});

// Event Listeners
function setupEventListeners() {
    if (generateBtn) generateBtn.addEventListener('click', generateSQL);
    if (executeBtn) executeBtn.addEventListener('click', executeSQL);
    if (clearBtn) clearBtn.addEventListener('click', clearAll);
    if (copySqlBtn) copySqlBtn.addEventListener('click', copySQL);
    
    // New layout event listeners
    if (executeBtn && sqlEditor) {
        executeBtn.addEventListener('click', executeSQLFromEditor);
    }
    
    if (clearBtn && sqlEditor) {
        clearBtn.addEventListener('click', () => {
            sqlEditor.value = '';
            if (resultsPanel) {
                resultsPanel.innerHTML = '<div class="text-muted text-center py-5">Execute a query to see results</div>';
            }
        });
    }
    
    if (assistantSend && assistantInput) {
        assistantSend.addEventListener('click', sendAssistantMessage);
        assistantInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                sendAssistantMessage();
            }
        });
    }
    
    // Toggle panels
    if (hideSchemaBtn) {
        hideSchemaBtn.addEventListener('click', () => {
            const leftPanel = document.getElementById('leftPanel');
            const mainLayout = document.querySelector('.main-layout');
            if (leftPanel.style.display === 'none') {
                leftPanel.style.display = 'block';
                mainLayout.classList.remove('hide-left');
                hideSchemaBtn.textContent = 'Hide Schema';
            } else {
                leftPanel.style.display = 'none';
                mainLayout.classList.add('hide-left');
                hideSchemaBtn.textContent = 'Show Schema';
            }
        });
    }
    
    if (hideAssistantBtn) {
        hideAssistantBtn.addEventListener('click', () => {
            const rightPanel = document.getElementById('rightPanel');
            const mainLayout = document.querySelector('.main-layout');
            if (rightPanel.style.display === 'none') {
                rightPanel.style.display = 'flex';
                mainLayout.classList.remove('hide-right');
                hideAssistantBtn.textContent = 'Hide AI Assistant';
            } else {
                rightPanel.style.display = 'none';
                mainLayout.classList.add('hide-right');
                hideAssistantBtn.textContent = 'Show AI Assistant';
            }
        });
    }
    
    // Enter to generate (old layout)
    if (queryInput) {
        queryInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && e.ctrlKey) {
                generateSQL();
            }
        });
    }
    
    // F5 to execute
    window.addEventListener('keydown', (e) => {
        if (e.key === 'F5') {
            e.preventDefault();
            if (sqlEditor) {
                executeSQLFromEditor();
            } else if (currentSQL) {
                executeSQL();
            }
        }
    });
    
    // Toggle sections (old layout)
    if (examplesToggle) examplesToggle.addEventListener('click', () => toggleSection(examplesContent, examplesToggle));
    if (dbInfoToggle) dbInfoToggle.addEventListener('click', () => toggleSection(dbInfoContent, dbInfoToggle));
}

// Database File Management
function setupDbFileManagement() {
    const loadDbBtn = document.getElementById('loadDbBtn');
    const dbFilesList = document.getElementById('dbFilesList');
    
    // Load DB button
    if (loadDbBtn && dbFileInput) {
        loadDbBtn.addEventListener('click', () => {
            dbFileInput.click();
        });
        
        dbFileInput.addEventListener('change', handleFileSelect);
    }
    
    // Right-click context menu on DB files
    if (dbFilesList) {
        dbFilesList.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            const dbItem = e.target.closest('.db-file-item');
            if (dbItem) {
                showContextMenu(e.clientX, e.clientY, dbItem);
            }
        });
        
        // Click to switch DB
        dbFilesList.addEventListener('click', (e) => {
            const dbItem = e.target.closest('.db-file-item');
            if (dbItem) {
                switchDatabase(dbItem.dataset.db);
            }
        });
    }
    
    // Hide context menu on click outside
    document.addEventListener('click', () => {
        if (dbContextMenu) {
            dbContextMenu.style.display = 'none';
        }
    });
    
    // Context menu actions
    const contextLoadDb = document.getElementById('contextLoadDb');
    const contextUnloadDb = document.getElementById('contextUnloadDb');
    const contextRefreshDb = document.getElementById('contextRefreshDb');
    
    if (contextLoadDb) {
        contextLoadDb.addEventListener('click', () => {
            dbFileInput.click();
            dbContextMenu.style.display = 'none';
        });
    }
    
    if (contextUnloadDb) {
        contextUnloadDb.addEventListener('click', () => {
            const activeItem = document.querySelector('.db-file-item.active');
            if (activeItem) {
                unloadDatabase(activeItem.dataset.db);
            }
            dbContextMenu.style.display = 'none';
        });
    }
    
    if (contextRefreshDb) {
        contextRefreshDb.addEventListener('click', () => {
            loadDatabaseInfo();
            dbContextMenu.style.display = 'none';
        });
    }
}

async function handleFileSelect(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;
    
    for (let file of files) {
        if (file.name.endsWith('.db') || file.name.endsWith('.sqlite') || file.name.endsWith('.sqlite3')) {
            await uploadAndSwitchDatabase(file);
        }
    }
    
    // Clear input
    event.target.value = '';
}

async function uploadAndSwitchDatabase(file) {
    const dbFilesList = document.getElementById('dbFilesList');
    if (!dbFilesList) return;
    
    // Check if already loaded
    const existing = dbFilesList.querySelector(`[data-db="${file.name}"]`);
    if (existing) {
        // File already loaded, just switch to it
        await switchDatabase(file.name);
        return;
    }
    
    showLoading();
    
    try {
        // Upload file to server
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch('/api/upload-db', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Reload the entire database list to include the new file
            await loadAvailableDatabases();
            
            // Switch to the newly uploaded database
            await switchDatabase(file.name);
        } else {
            alert('Failed to load database: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        console.error('Error uploading database:', error);
        alert('Error uploading database: ' + error.message);
    } finally {
        hideLoading();
    }
}

function addDatabaseFile(file) {
    // Deprecated - use uploadAndSwitchDatabase instead
    uploadAndSwitchDatabase(file);
}

async function switchDatabase(dbName) {
    const dbItem = document.querySelector(`[data-db="${dbName}"]`);
    if (!dbItem || !dbItem.dataset.path) {
        console.warn('Database item not found or no path:', dbName);
        return;
    }
    
    if (!showLoading) {
        console.error('showLoading function not found');
        return;
    }
    
    showLoading();
    
    try {
        // Tell backend to switch database
        const response = await fetch('/api/switch-db', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: dbItem.dataset.path })
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Update active state
            const allItems = document.querySelectorAll('.db-file-item');
            allItems.forEach(item => {
                if (item.dataset.db === dbName) {
                    item.classList.add('active');
                } else {
                    item.classList.remove('active');
                }
            });
            
            activeDatabase = dbName;
            
            // Update UI header
            const headerStatus = document.querySelector('.card-header-custom .text-muted');
            if (headerStatus) {
                headerStatus.textContent = dbName;
            }
            
            // Load tables list in left panel
            await loadDatabaseTables();
        } else {
            alert('Failed to switch database: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        console.error('Error switching database:', error);
        alert('Error switching database: ' + error.message);
    } finally {
        if (hideLoading) {
            hideLoading();
        }
    }
}

async function loadDatabaseTables() {
    const resultsOutput = document.getElementById('resultsPanel');
    if (!resultsOutput) {
        console.warn('resultsPanel element not found');
        return;
    }
    
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (data.success) {
            const stats = data.stats;
            
            if (stats.tables.length === 0) {
                resultsOutput.innerHTML = '<div class="text-muted small py-3 text-center">No tables found</div>';
                return;
            }
            
            // Create split view: tables list on left, data on right
            let html = `
                <div style="display: flex; height: 100%; width: 100%;">
                    <div class="tables-sidebar" style="width: 250px; border-right: 1px solid var(--border-color); overflow-y: auto; background-color: var(--bg-dark); flex-shrink: 0;">
                        <div style="padding: 12px; border-bottom: 1px solid var(--border-color);">
                            <div style="font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px;">Tables (${stats.tables.length})</div>
                        </div>
                        <div class="tables-list">
            `;
            
            stats.tables.forEach((table, index) => {
                const colCount = table.column_count || 0;
                html += `
                    <div class="table-list-item ${index === 0 ? 'active' : ''}" data-table="${escapeHtml(table.name)}" onclick="loadTableData('${escapeHtml(table.name, true)}')">
                        <div style="font-weight: 500; font-size: 12px; margin-bottom: 3px;">${escapeHtml(table.name)}</div>
                        <div style="font-size: 10px; color: var(--text-muted);">${table.row_count} rows • ${colCount} cols</div>
                    </div>
                `;
            });
            
            html += `
                        </div>
                    </div>
                    <div class="table-data-container" style="flex: 1; min-width: 0; display: flex; flex-direction: column;">
                        <div class="text-muted small text-center py-5">Select a table to view data</div>
                    </div>
                </div>
            `;
            
            resultsOutput.innerHTML = html;
            
            // Auto-load first table
            if (stats.tables.length > 0) {
                await loadTableData(stats.tables[0].name);
            }
        }
    } catch (error) {
        console.error('Failed to load database tables:', error);
        resultsOutput.innerHTML = '<div class="text-muted small py-3 text-center">Failed to load tables</div>';
    }
}

async function loadTableData(tableName, offset = 0, append = false) {
    const tableDataContainer = document.querySelector('.table-data-container');
    const sqlEditor = document.getElementById('sqlEditor');
    
    if (!tableDataContainer) {
        console.warn('table-data-container not found');
        return;
    }
    
    // Update active state in table list
    const allTableItems = document.querySelectorAll('.table-list-item');
    allTableItems.forEach(item => {
        if (item.dataset.table === tableName) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });
    
    if (!append) {
        showLoading();
    }
    
    try {
        const pageSize = 100; // Load 100 rows at a time
        const sql = `SELECT * FROM ${tableName}`;
        
        // Update SQL editor only on first load
        if (sqlEditor && !append) {
            sqlEditor.value = sql;
        }
        
        // Execute query with pagination
        const response = await fetch('/api/execute', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                sql: sql,
                limit: pageSize,
                offset: offset
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            if (append) {
                appendTableData(data, tableName, offset);
            } else {
                displayTableDataInContainer(data, tableName, offset);
            }
        } else {
            if (!append) {
                tableDataContainer.innerHTML = `<div class="text-danger small text-center py-4">Error: ${escapeHtml(data.error || 'Unknown error')}</div>`;
            }
        }
    } catch (error) {
        console.error('Error loading table data:', error);
        if (!append) {
            tableDataContainer.innerHTML = `<div class="text-danger small text-center py-4">Error loading table data</div>`;
        }
    } finally {
        if (!append) {
            hideLoading();
        }
    }
}

function displayTableDataInContainer(data, tableName, currentOffset = 0) {
    const tableDataContainer = document.querySelector('.table-data-container');
    if (!tableDataContainer) return;
    
    if (data.rows && data.rows.length > 0) {
        const columns = data.columns || Object.keys(data.rows[0]);
        const pageSize = 100;
        const hasMore = data.rows.length === pageSize;
        
        let html = `
            <div style="padding: 12px; border-bottom: 1px solid var(--border-color); background-color: var(--bg-panel); flex-shrink: 0;">
                <div style="font-size: 13px; font-weight: 500; color: var(--text-light);">${escapeHtml(tableName)}</div>
                <div style="font-size: 11px; color: var(--text-muted); margin-top: 2px;">
                    Showing rows ${currentOffset + 1} - ${currentOffset + data.rows.length} × ${columns.length} columns
                </div>
            </div>
            <div class="table-scroll-container" style="flex: 1; overflow: auto; min-height: 0;" data-table="${escapeHtml(tableName)}" data-offset="${currentOffset + data.rows.length}" data-has-more="${hasMore}">
                <table class="table table-sm table-dark table-striped" style="margin: 0; width: max-content; min-width: 100%;">
                    <thead style="position: sticky; top: 0; z-index: 10; background-color: var(--bg-panel);">
                        <tr>
        `;
        html += columns.map(col => '<th style="white-space: nowrap; padding: 8px 12px; min-width: 120px;">' + escapeHtml(col) + '</th>').join('');
        html += '</tr></thead><tbody class="table-body">';
        html += data.rows.map(row => {
            return '<tr>' + columns.map(col => '<td style="white-space: nowrap; padding: 6px 12px; min-width: 120px;">' + escapeHtml(String(row[col] ?? '')) + '</td>').join('') + '</tr>';
        }).join('');
        
        if (hasMore) {
            html += `<tr><td colspan="${columns.length}" style="text-align: center; padding: 20px;">
                <button class="btn btn-sm btn-secondary" onclick="loadMoreRows('${escapeHtml(tableName, true)}')">
                    Load More Rows
                </button>
            </td></tr>`;
        }
        
        html += '</tbody></table></div>';
        
        tableDataContainer.innerHTML = html;
        
        // Add scroll event listener for infinite scroll
        setupInfiniteScroll();
        
        // Update row count
        const rowCount = document.getElementById('rowCount');
        if (rowCount) {
            rowCount.textContent = `${currentOffset + data.rows.length}${hasMore ? '+' : ''} rows`;
        }
    } else {
        tableDataContainer.innerHTML = '<div class="text-success small text-center py-4">Table is empty (0 rows)</div>';
        const rowCount = document.getElementById('rowCount');
        if (rowCount) {
            rowCount.textContent = '0 rows';
        }
    }
}

function appendTableData(data, tableName, currentOffset) {
    const tableBody = document.querySelector('.table-body');
    const loadMoreBtn = document.querySelector('.table-body tr:last-child td button');
    
    if (!tableBody) return;
    
    // Remove "Load More" button if exists
    if (loadMoreBtn) {
        loadMoreBtn.closest('tr').remove();
    }
    
    if (data.rows && data.rows.length > 0) {
        const columns = data.columns || Object.keys(data.rows[0]);
        const pageSize = 100;
        const hasMore = data.rows.length === pageSize;
        
        let html = data.rows.map(row => {
            return '<tr>' + columns.map(col => '<td style="white-space: nowrap; padding: 6px 12px; min-width: 120px;">' + escapeHtml(String(row[col] ?? '')) + '</td>').join('') + '</tr>';
        }).join('');
        
        if (hasMore) {
            html += `<tr><td colspan="${columns.length}" style="text-align: center; padding: 20px;">
                <button class="btn btn-sm btn-secondary" onclick="loadMoreRows('${escapeHtml(tableName, true)}')">
                    Load More Rows
                </button>
            </td></tr>`;
        }
        
        tableBody.insertAdjacentHTML('beforeend', html);
        
        // Update scroll container attributes
        const scrollContainer = document.querySelector('.table-scroll-container');
        if (scrollContainer) {
            scrollContainer.dataset.offset = currentOffset + data.rows.length;
            scrollContainer.dataset.hasMore = hasMore;
        }
        
        // Update row count
        const rowCount = document.getElementById('rowCount');
        if (rowCount) {
            const totalRows = currentOffset + data.rows.length;
            rowCount.textContent = `${totalRows}${hasMore ? '+' : ''} rows`;
        }
        
        // Update header
        const headerDiv = document.querySelector('.table-data-container > div:first-child > div:last-child');
        if (headerDiv) {
            const totalRows = currentOffset + data.rows.length;
            headerDiv.textContent = `Showing rows 1 - ${totalRows} × ${columns.length} columns`;
        }
    }
}

function loadMoreRows(tableName) {
    const scrollContainer = document.querySelector('.table-scroll-container');
    if (!scrollContainer) return;
    
    const offset = parseInt(scrollContainer.dataset.offset) || 0;
    const hasMore = scrollContainer.dataset.hasMore === 'true';
    
    if (hasMore) {
        loadTableData(tableName, offset, true);
    }
}

function setupInfiniteScroll() {
    const scrollContainer = document.querySelector('.table-scroll-container');
    if (!scrollContainer) return;
    
    // Remove previous listener
    scrollContainer.removeEventListener('scroll', handleScroll);
    
    // Add new listener
    scrollContainer.addEventListener('scroll', handleScroll);
}

let isLoadingMore = false;

function handleScroll(e) {
    if (isLoadingMore) return;
    
    const container = e.target;
    const scrollTop = container.scrollTop;
    const scrollHeight = container.scrollHeight;
    const clientHeight = container.clientHeight;
    
    // Load more when scrolled to 80% of the content
    if (scrollTop + clientHeight >= scrollHeight * 0.8) {
        const tableName = container.dataset.table;
        const offset = parseInt(container.dataset.offset) || 0;
        const hasMore = container.dataset.hasMore === 'true';
        
        if (hasMore && tableName) {
            isLoadingMore = true;
            loadTableData(tableName, offset, true).finally(() => {
                isLoadingMore = false;
            });
        }
    }
}

function unloadDatabase(dbName) {
    const dbFilesList = document.getElementById('dbFilesList');
    if (!dbFilesList) return;
    
    const item = dbFilesList.querySelector(`[data-db="${dbName}"]`);
    if (item) {
        const wasActive = item.classList.contains('active');
        item.remove();
        
        loadedDatabases = loadedDatabases.filter(db => db !== dbName);
        
        // If was active, switch to first available
        if (wasActive && loadedDatabases.length > 0) {
            switchDatabase(loadedDatabases[0]);
        } else if (wasActive) {
            activeDatabase = null;
            const headerStatus = document.querySelector('.card-header-custom .text-muted');
            if (headerStatus) {
                headerStatus.textContent = 'No active connection';
            }
        }
    }
}

function showContextMenu(x, y, dbItem) {
    if (!dbContextMenu) return;
    
    dbContextMenu.style.display = 'block';
    dbContextMenu.style.left = x + 'px';
    dbContextMenu.style.top = y + 'px';
    
    // Store current item for context actions
    dbContextMenu.dataset.currentDb = dbItem.dataset.db;
}

// Execute SQL from editor (new layout)
async function executeSQLFromEditor() {
    if (!sqlEditor) return;
    
    const sql = sqlEditor.value.trim();
    if (!sql) {
        showResultsInPanel('<div class="text-warning small">No SQL to execute</div>');
        return;
    }
    
    showLoading();
    
    try {
        const response = await fetch('/api/execute', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sql: sql })
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayResultsInPanel(data);
        } else {
            showResultsInPanel('<div class="text-danger small">Error: ' + escapeHtml(data.error || 'Unknown error') + '</div>');
        }
    } catch (error) {
        showResultsInPanel('<div class="text-danger small">Execution failed: ' + escapeHtml(error.message) + '</div>');
    } finally {
        hideLoading();
    }
}

// Display results in panel (new layout)
function displayResultsInPanel(data) {
    const resultsOutput = document.getElementById('resultsPanel');
    if (!resultsOutput) return;
    
    if (data.rows && data.rows.length > 0) {
        const columns = data.columns || Object.keys(data.rows[0]);
        let html = '<div class="table-responsive"><table class="table table-sm table-dark table-striped"><thead><tr>';
        html += columns.map(col => '<th>' + escapeHtml(col) + '</th>').join('');
        html += '</tr></thead><tbody>';
        html += data.rows.map(row => {
            return '<tr>' + columns.map(col => '<td>' + escapeHtml(String(row[col] ?? '')) + '</td>').join('') + '</tr>';
        }).join('');
        html += '</tbody></table></div>';
        
        resultsOutput.innerHTML = html;
        
        // Update row count
        const rowCount = document.getElementById('rowCount');
        if (rowCount) {
            rowCount.textContent = data.rows.length + ' rows';
        }
    } else {
        resultsOutput.innerHTML = '<div class="text-success small text-center py-4">Query executed successfully. No rows returned.</div>';
        const rowCount = document.getElementById('rowCount');
        if (rowCount) {
            rowCount.textContent = '0 rows';
        }
    }
}

// Show results in panel (simple message)
function showResultsInPanel(html) {
    const resultsOutput = document.getElementById('resultsPanel');
    if (resultsOutput) {
        resultsOutput.innerHTML = html;
    }
}

// Send assistant message (new layout)
async function sendAssistantMessage() {
    if (!assistantInput || !assistantPane) return;
    
    const question = assistantInput.value.trim();
    if (!question) return;
    
    // Add user message
    appendMessage('You', question, true);
    assistantInput.value = '';
    
    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: question })
        });
        
        const data = await response.json();
        
        if (data.success && data.sql) {
            // Put SQL in editor
            if (sqlEditor) {
                sqlEditor.value = data.sql;
            }
            appendMessage('AI', 'Generated SQL (see editor):', false);
        } else {
            appendMessage('AI', data.error || 'Failed to generate SQL', false);
        }
    } catch (error) {
        appendMessage('AI', 'Error: ' + error.message, false);
    }
}

// Append message to assistant pane
function appendMessage(sender, text, isUser) {
    if (!assistantPane) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message-bubble ' + (isUser ? 'message-user' : 'message-ai');
    
    const label = document.createElement('div');
    label.className = 'message-label';
    label.textContent = sender;
    
    const content = document.createElement('div');
    content.textContent = text;
    
    messageDiv.appendChild(label);
    messageDiv.appendChild(content);
    assistantPane.appendChild(messageDiv);
    
    // Scroll to bottom
    assistantPane.scrollTop = assistantPane.scrollHeight;
}

// Toggle collapsible sections
function toggleSection(content, icon) {
    if (!content || !icon) return;
    content.classList.toggle('collapsed');
    icon.classList.toggle('collapsed');
}

// Show/Hide Loading
function showLoading() {
    if (loadingOverlay) {
        loadingOverlay.style.display = 'flex';
    }
}

function hideLoading() {
    if (loadingOverlay) {
        loadingOverlay.style.display = 'none';
    }
}

// Generate SQL from natural language
async function generateSQL() {
    const query = queryInput.value.trim();
    
    if (!query) {
        showError('Please enter a query');
        return;
    }
    
    currentQuery = query;
    hideError();
    hideResults();
    showLoading();
    
    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ query: query })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentSQL = data.sql;
            displaySQL(data.sql);
            displayContext(data.context);
            executeBtn.disabled = false;
            copySqlBtn.style.display = 'inline-block';
        } else {
            showError(data.error || 'Failed to generate SQL');
        }
    } catch (error) {
        showError('Network error: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Execute SQL query
async function executeSQL() {
    if (!currentSQL) {
        showError('No SQL to execute');
        return;
    }
    
    console.log('[DEBUG] Executing SQL:', currentSQL);
    
    hideError();
    hideResults();
    showLoading();
    
    try {
        const response = await fetch('/api/execute', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ sql: currentSQL })
        });
        
        console.log('[DEBUG] Response status:', response.status);
        
        const data = await response.json();
        console.log('[DEBUG] Response data:', data);
        
        if (data.success) {
            displayResults(data);
        } else {
            showError(data.error || 'Failed to execute SQL');
        }
    } catch (error) {
        console.error('[ERROR] Execute error:', error);
        showError('Network error: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Display SQL
function displaySQL(sql) {
    console.log('[DEBUG] Displaying SQL:', sql);
    sqlOutput.innerHTML = `<code>${escapeHtml(sql)}</code>`;
}

// Display context info
function displayContext(context) {
    if (!context) {
        contextInfo.style.display = 'none';
        return;
    }
    
    contextInfo.style.display = 'block';
    contextInfo.innerHTML = `
        <h4>🔍 Context Information</h4>
        <ul>
            <li><strong>Intent:</strong> ${context.intent}</li>
            <li><strong>Tables:</strong> ${context.tables_context.join(', ') || 'None'}</li>
            ${context.mentioned_tables.length > 0 ? 
                `<li><strong>Mentioned:</strong> ${context.mentioned_tables.join(', ')}</li>` : ''}
            <li><strong>Context JSON:</strong> ${context.json_path}</li>
        </ul>
    `;
}

// Display results
function displayResults(data) {
    resultsSection.style.display = 'block';
    
    if (data.rows && data.rows.length > 0) {
        // Display table results
        const columns = data.columns || Object.keys(data.rows[0]);
        
        let html = `
            <div class="results-message">
                ✅ Query executed successfully. Found ${data.rowcount} row(s).
            </div>
            <table class="results-table">
                <thead>
                    <tr>
                        ${columns.map(col => `<th>${escapeHtml(col)}</th>`).join('')}
                    </tr>
                </thead>
                <tbody>
                    ${data.rows.map(row => `
                        <tr>
                            ${columns.map(col => `<td>${escapeHtml(String(row[col] || ''))}</td>`).join('')}
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        
        resultsOutput.innerHTML = html;
    } else {
        // Display success message for INSERT/UPDATE/DELETE
        resultsOutput.innerHTML = `
            <div class="results-message">
                ✅ ${data.message || `Query executed successfully. ${data.rowcount} row(s) affected.`}
            </div>
        `;
    }
}

// Show error
function showError(message) {
    errorSection.style.display = 'block';
    errorOutput.textContent = message;
}

// Hide error
function hideError() {
    errorSection.style.display = 'none';
}

// Hide results
function hideResults() {
    resultsSection.style.display = 'none';
}

// Copy SQL to clipboard
function copySQL() {
    navigator.clipboard.writeText(currentSQL).then(() => {
        const originalText = copySqlBtn.textContent;
        copySqlBtn.textContent = '✅ Copied!';
        setTimeout(() => {
            copySqlBtn.textContent = originalText;
        }, 2000);
    });
}

// Clear all
function clearAll() {
    queryInput.value = '';
    currentSQL = '';
    currentQuery = '';
    sqlOutput.innerHTML = '<p class="placeholder">Generated SQL will appear here...</p>';
    hideError();
    hideResults();
    executeBtn.disabled = true;
    copySqlBtn.style.display = 'none';
    contextInfo.style.display = 'none';
}

// Load examples
async function loadExamples() {
    try {
        const response = await fetch('/api/examples');
        const data = await response.json();
        
        if (data.success) {
            let html = '';
            data.examples.forEach(category => {
                html += `
                    <div class="example-category">
                        <h4>${category.category}</h4>
                        ${category.queries.map(query => 
                            `<div class="example-query" onclick="useExample('${escapeHtml(query, true)}')">${escapeHtml(query)}</div>`
                        ).join('')}
                    </div>
                `;
            });
            examplesContent.innerHTML = html;
        }
    } catch (error) {
        examplesContent.innerHTML = '<p class="loading">Failed to load examples</p>';
    }
}

// Load available databases from folder
async function loadAvailableDatabases() {
    const dbFilesList = document.getElementById('dbFilesList');
    if (!dbFilesList) {
        console.warn('dbFilesList element not found');
        return;
    }
    
    try {
        const response = await fetch('/api/list-db-files');
        const data = await response.json();
        
        if (data.success && data.files.length > 0) {
            dbFilesList.innerHTML = '';
            
            let hasActiveDb = false;
            
            data.files.forEach(file => {
                const dbItem = document.createElement('div');
                dbItem.className = 'db-file-item' + (file.is_active ? ' active' : '');
                dbItem.dataset.db = file.name;
                dbItem.dataset.path = file.path;
                dbItem.innerHTML = `
                    <span class="db-icon">📁</span>
                    <div class="db-file-info">
                        <div class="db-name">${escapeHtml(file.name)}</div>
                        <div class="db-meta">${file.size} • ${file.modified}</div>
                    </div>
                `;
                
                dbFilesList.appendChild(dbItem);
                
                if (file.is_active) {
                    activeDatabase = file.name;
                    loadedDatabases.push(file.name);
                    hasActiveDb = true;
                }
            });
            
            // Auto-load tables for active database
            if (hasActiveDb) {
                await loadDatabaseTables();
            }
        } else {
            dbFilesList.innerHTML = '<div class="text-muted small py-3 text-center">No database files found</div>';
        }
    } catch (error) {
        console.error('Failed to load available databases:', error);
        dbFilesList.innerHTML = '<div class="text-muted small py-3 text-center">Failed to load databases</div>';
    }
}

// Load database info
// Legacy function - replaced by loadDatabaseTables
async function loadDatabaseInfo() {
    await loadDatabaseTables();
}

// Use example query
function useExample(query) {
    queryInput.value = query;
    queryInput.focus();
}

// View table schema
async function viewTableSchema(tableName) {
    queryInput.value = `Show schema for ${tableName} table`;
    queryInput.focus();
}

// Utility: Escape HTML
function escapeHtml(text, forAttribute = false) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    const escaped = text.replace(/[&<>"']/g, m => map[m]);
    return forAttribute ? escaped.replace(/'/g, "\\'") : escaped;
}

// AI Provider Management
const providerModels = {
    gemini: {
        'Production Models': [
            'gemini-2.5-flash',
            'gemini-2.0-flash',
            'gemini-1.5-pro'
        ]
    },
    groq: {
        'Production Models (Recommended)': [
            'llama-3.3-70b-versatile',
            'llama-3.1-8b-instant',
            'openai/gpt-oss-120b',
            'openai/gpt-oss-20b'
        ],
        'AI Systems (Agents with Tools)': [
            'groq/compound',
            'groq/compound-mini'
        ],
        'Preview Models (Latest)': [
            'meta-llama/llama-4-maverick-17b-128e-instruct',
            'meta-llama/llama-4-scout-17b-16e-instruct',
            'moonshotai/kimi-k2-instruct-0905',
            'openai/gpt-oss-safeguard-20b',
            'qwen/qwen3-32b'
        ],
        'Safety & Moderation': [
            'meta-llama/llama-guard-4-12b'
        ],
        'Other Models': [
            'mixtral-8x7b-32768',
            'gemma2-9b-it',
            'gemma-7b-it'
        ]
    }
};

// Load available AI providers
async function loadProviders() {
    const providerSelect = document.getElementById('providerSelect');
    const modelSelect = document.getElementById('modelSelect');
    
    if (!providerSelect || !modelSelect) {
        console.warn('Provider/model select elements not found');
        return;
    }
    
    try {
        const response = await fetch('/api/providers');
        const data = await response.json();
        
        if (data.success) {
            // Set current provider
            providerSelect.value = data.current_provider;
            
            // Update models for current provider
            updateModelsList(data.current_provider, data.current_model);
            
            // Add provider change event listener
            providerSelect.addEventListener('change', async (e) => {
                const provider = e.target.value;
                updateModelsList(provider);
                
                // Auto-switch provider when changed
                const modelValue = modelSelect.value;
                await switchProvider(provider, modelValue);
            });
            
            // Add model change event listener
            modelSelect.addEventListener('change', async (e) => {
                const provider = providerSelect.value;
                const model = e.target.value;
                await switchProvider(provider, model);
            });
        }
    } catch (error) {
        console.error('Failed to load providers:', error);
    }
}

// Update models dropdown based on provider
function updateModelsList(provider, selectedModel = null) {
    const modelSelect = document.getElementById('modelSelect');
    if (!modelSelect) return;
    
    const modelGroups = providerModels[provider] || {};
    
    modelSelect.innerHTML = '';
    
    // Create optgroups for categorized models
    for (const [category, models] of Object.entries(modelGroups)) {
        const optgroup = document.createElement('optgroup');
        optgroup.label = category;
        
        models.forEach(model => {
            const option = document.createElement('option');
            option.value = model;
            option.textContent = model;
            if (selectedModel && model === selectedModel) {
                option.selected = true;
            }
            optgroup.appendChild(option);
        });
        
        modelSelect.appendChild(optgroup);
    }
    
    // Select first model if none selected
    if (!selectedModel && Object.keys(modelGroups).length > 0) {
        const firstCategory = Object.values(modelGroups)[0];
        if (firstCategory && firstCategory.length > 0) {
            modelSelect.value = firstCategory[0];
        }
    }
}

// Switch AI provider
async function switchProvider(provider, model) {
    try {
        const response = await fetch('/api/switch-provider', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ provider, model })
        });
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`Switched to ${provider}: ${model}`);
            showNotification(`Switched to ${provider.toUpperCase()}: ${model}`, 'success');
        } else {
            console.error('Provider switch failed:', data.error);
            showNotification(`Failed to switch provider: ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('Failed to switch provider:', error);
        showNotification(`Failed to switch provider: ${error.message}`, 'error');
    }
}

// Show notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type === 'error' ? 'danger' : 'success'} position-fixed top-0 start-50 translate-middle-x mt-3`;
    notification.style.zIndex = '9999';
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Load providers on page load
document.addEventListener('DOMContentLoaded', () => {
    loadProviders();
});
