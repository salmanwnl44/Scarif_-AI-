// SQL AI Assistant - JavaScript

let currentSQL = '';
let currentQuery = '';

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

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadExamples();
    loadDatabaseInfo();
    setupEventListeners();
});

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
}

// Toggle collapsible sections
function toggleSection(content, icon) {
    content.classList.toggle('collapsed');
    icon.classList.toggle('collapsed');
}

// Show/Hide Loading
function showLoading() {
    loadingOverlay.style.display = 'flex';
}

function hideLoading() {
    loadingOverlay.style.display = 'none';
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

// Load database info
async function loadDatabaseInfo() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (data.success) {
            const stats = data.stats;
            let html = `
                <div style="margin-bottom: 15px;">
                    <strong>Total Tables:</strong> ${stats.total_tables}
                </div>
            `;
            
            stats.tables.forEach(table => {
                html += `
                    <div class="table-item" onclick="viewTableSchema('${table.name}')">
                        <div style="font-weight: 600;">${table.name}</div>
                        <div class="table-stats">
                            <span>${table.row_count} rows</span>
                            <span>${table.column_count} columns</span>
                        </div>
                    </div>
                `;
            });
            
            dbInfoContent.innerHTML = html;
        }
    } catch (error) {
        dbInfoContent.innerHTML = '<p class="loading">Failed to load database info</p>';
    }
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
