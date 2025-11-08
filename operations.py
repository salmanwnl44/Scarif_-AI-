"""SQLExecutor class to run SQL queries on SQLite database."""
import sqlite3
import os
from typing import Optional, List, Dict, Any


class SQLExecutor:
    """Execute SQL queries on a SQLite database."""
    
    def __init__(self, db_path: str):
        """Initialize with database path.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.connection: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None
    
    def connect(self):
        """Connect to the database."""
        if not self.connection:
            # Allow connections to be used across threads (needed for Flask)
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row  # Enable dict-like access
            self.cursor = self.connection.cursor()
    
    def disconnect(self):
        """Close the database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
            self.cursor = None
    
    def execute(self, sql: str, params: tuple = ()) -> Dict[str, Any]:
        """Execute a SQL query and return results.
        
        Args:
            sql: SQL query string
            params: Optional parameters for parameterized queries
            
        Returns:
            Dictionary with 'rows', 'rowcount', and 'description' keys
        """
        self.connect()
        
        try:
            self.cursor.execute(sql, params)
            self.connection.commit()
            
            # For SELECT queries, fetch results
            if sql.strip().upper().startswith('SELECT'):
                rows = [dict(row) for row in self.cursor.fetchall()]
                return {
                    'success': True,
                    'rows': rows,
                    'rowcount': len(rows),
                    'description': self.cursor.description
                }
            else:
                # For INSERT, UPDATE, DELETE, CREATE, etc.
                return {
                    'success': True,
                    'rows': [],
                    'rowcount': self.cursor.rowcount,
                    'description': None,
                    'message': f"Query executed successfully. {self.cursor.rowcount} row(s) affected."
                }
                
        except sqlite3.Error as e:
            return {
                'success': False,
                'error': str(e),
                'rows': [],
                'rowcount': 0
            }
    
    def execute_script(self, sql_script: str) -> Dict[str, Any]:
        """Execute multiple SQL statements (script).
        
        Args:
            sql_script: Multiple SQL statements separated by semicolons
            
        Returns:
            Dictionary with success status and message
        """
        self.connect()
        
        try:
            self.cursor.executescript(sql_script)
            self.connection.commit()
            return {
                'success': True,
                'message': 'Script executed successfully.'
            }
        except sqlite3.Error as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_tables(self) -> List[str]:
        """Get list of all tables in the database.
        
        Returns:
            List of table names
        """
        result = self.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        if result['success']:
            return [row['name'] for row in result['rows']]
        return []
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column information dictionaries
        """
        result = self.execute(f"PRAGMA table_info({table_name})")
        if result['success']:
            return result['rows']
        return []
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
