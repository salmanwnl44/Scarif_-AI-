"""Database Retrieval Layer - Context extraction for SQL generation.

This module creates enriched JSON context from natural language prompts
by analyzing database schemas, tables, and relationships.
"""
import json
import os
import re
from typing import Dict, List, Any, Optional
from operations import SQLExecutor


class DatabaseRetriever:
    """Extract database context and create enriched JSON for SQL generation."""
    
    def __init__(self, db_path: str, temp_json_dir: str = "./temp"):
        """Initialize the retriever.
        
        Args:
            db_path: Path to SQLite database
            temp_json_dir: Directory to store temporary JSON files
        """
        self.db_path = db_path
        self.temp_json_dir = temp_json_dir
        self.executor = SQLExecutor(db_path)
        
        # Create temp directory if it doesn't exist
        os.makedirs(temp_json_dir, exist_ok=True)
    
    def _extract_table_names_from_prompt(self, prompt: str) -> List[str]:
        """Extract potential table names mentioned in the prompt.
        
        Args:
            prompt: Natural language prompt
            
        Returns:
            List of table names found in prompt
        """
        # Get all tables in database
        all_tables = self.executor.get_tables()
        
        # Find tables mentioned in prompt (case-insensitive)
        prompt_lower = prompt.lower()
        mentioned_tables = []
        
        for table in all_tables:
            if table.lower() in prompt_lower:
                mentioned_tables.append(table)
        
        # Also check for common variations (singular/plural)
        for table in all_tables:
            table_lower = table.lower()
            # Check if plural form is mentioned (simple heuristic)
            if table_lower.endswith('s'):
                singular = table_lower[:-1]
                if singular in prompt_lower:
                    if table not in mentioned_tables:
                        mentioned_tables.append(table)
            else:
                plural = table_lower + 's'
                if plural in prompt_lower:
                    if table not in mentioned_tables:
                        mentioned_tables.append(table)
        
        return mentioned_tables
    
    def _get_table_details(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary with table details
        """
        schema = self.executor.get_table_schema(table_name)
        
        # Get sample data (first 3 rows)
        sample_result = self.executor.execute(
            f"SELECT * FROM {table_name} LIMIT 3"
        )
        sample_data = sample_result.get('rows', []) if sample_result['success'] else []
        
        # Get row count
        count_result = self.executor.execute(
            f"SELECT COUNT(*) as count FROM {table_name}"
        )
        row_count = count_result['rows'][0]['count'] if count_result['success'] else 0
        
        # Build column details
        columns = []
        primary_keys = []
        
        for col in schema:
            col_info = {
                'name': col['name'],
                'type': col['type'],
                'nullable': not col['notnull'],
                'default': col['dflt_value']
            }
            
            if col['pk']:
                col_info['primary_key'] = True
                primary_keys.append(col['name'])
            
            columns.append(col_info)
        
        return {
            'table_name': table_name,
            'columns': columns,
            'primary_keys': primary_keys,
            'row_count': row_count,
            'sample_data': [dict(row) for row in sample_data]
        }
    
    def _get_foreign_keys(self, table_name: str) -> List[Dict[str, Any]]:
        """Get foreign key relationships for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of foreign key relationships
        """
        result = self.executor.execute(f"PRAGMA foreign_key_list({table_name})")
        
        if result['success']:
            fks = []
            for row in result['rows']:
                fks.append({
                    'column': row['from'],
                    'references_table': row['table'],
                    'references_column': row['to']
                })
            return fks
        return []
    
    def _detect_prompt_intent(self, prompt: str) -> str:
        """Detect the intent/operation type from prompt.
        
        Args:
            prompt: Natural language prompt
            
        Returns:
            Intent type (SELECT, INSERT, UPDATE, DELETE, CREATE, etc.)
        """
        prompt_lower = prompt.lower()
        
        # Pattern matching for intent detection
        if any(word in prompt_lower for word in ['show', 'select', 'get', 'find', 'list', 'display', 'retrieve', 'query', 'search']):
            return 'SELECT'
        elif any(word in prompt_lower for word in ['insert', 'add', 'create new', 'new record']):
            return 'INSERT'
        elif any(word in prompt_lower for word in ['update', 'change', 'modify', 'edit', 'set']):
            return 'UPDATE'
        elif any(word in prompt_lower for word in ['delete', 'remove', 'drop record']):
            return 'DELETE'
        elif any(word in prompt_lower for word in ['create table', 'new table', 'make table']):
            return 'CREATE'
        elif any(word in prompt_lower for word in ['alter table', 'modify table']):
            return 'ALTER'
        elif any(word in prompt_lower for word in ['drop table', 'delete table']):
            return 'DROP'
        else:
            return 'UNKNOWN'
    
    def create_context_json(self, natural_prompt: str, 
                           include_all_tables: bool = False) -> Dict[str, Any]:
        """Create enriched JSON context from natural language prompt.
        
        Args:
            natural_prompt: User's natural language question/request
            include_all_tables: If True, include all tables; otherwise only mentioned ones
            
        Returns:
            Dictionary with enriched context
        """
        # Detect intent
        intent = self._detect_prompt_intent(natural_prompt)
        
        # Extract mentioned tables
        mentioned_tables = self._extract_table_names_from_prompt(natural_prompt)
        
        # Get all tables if needed or if no specific tables mentioned
        all_tables = self.executor.get_tables()
        
        # Filter out system tables
        user_tables = [t for t in all_tables if t != 'sqlite_sequence']
        
        # Determine which tables to include in context
        if include_all_tables or not mentioned_tables:
            tables_to_include = user_tables
        else:
            tables_to_include = mentioned_tables
        
        # Build table details
        tables_context = []
        for table in tables_to_include:
            table_details = self._get_table_details(table)
            table_details['foreign_keys'] = self._get_foreign_keys(table)
            tables_context.append(table_details)
        
        # Build complete context
        context = {
            'prompt': natural_prompt,
            'intent': intent,
            'database': {
                'path': self.db_path,
                'total_tables': len(user_tables),
                'all_tables': user_tables
            },
            'mentioned_tables': mentioned_tables,
            'tables_context': tables_context,
            'metadata': {
                'timestamp': self._get_timestamp(),
                'context_completeness': 'full' if include_all_tables else 'targeted'
            }
        }
        
        return context
    
    def save_context_to_json(self, context: Dict[str, Any], 
                            filename: Optional[str] = None) -> str:
        """Save context to a temporary JSON file.
        
        Args:
            context: Context dictionary
            filename: Optional filename (auto-generated if not provided)
            
        Returns:
            Path to saved JSON file
        """
        if filename is None:
            # Generate filename from prompt (sanitized)
            prompt_slug = re.sub(r'[^a-zA-Z0-9]+', '_', context['prompt'][:50])
            filename = f"context_{prompt_slug}_{self._get_timestamp()}.json"
        
        filepath = os.path.join(self.temp_json_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(context, f, indent=2)
        
        return filepath
    
    def retrieve_and_save(self, natural_prompt: str, 
                         include_all_tables: bool = False) -> tuple[Dict[str, Any], str]:
        """Create context and save to JSON in one step.
        
        Args:
            natural_prompt: User's natural language question
            include_all_tables: Include all tables in context
            
        Returns:
            Tuple of (context_dict, json_filepath)
        """
        context = self.create_context_json(natural_prompt, include_all_tables)
        filepath = self.save_context_to_json(context)
        return context, filepath
    
    def load_context_from_json(self, filepath: str) -> Dict[str, Any]:
        """Load context from a JSON file.
        
        Args:
            filepath: Path to JSON file
            
        Returns:
            Context dictionary
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def format_context_for_prompt(self, context: Dict[str, Any]) -> str:
        """Format context as a string for inclusion in AI prompts.
        
        Args:
            context: Context dictionary
            
        Returns:
            Formatted string representation
        """
        lines = [
            "DATABASE CONTEXT:",
            f"Database: {context['database']['path']}",
            f"Total Tables: {context['database']['total_tables']}",
            f"Available Tables: {', '.join(context['database']['all_tables'])}",
            "",
            f"User Request Intent: {context['intent']}",
            ""
        ]
        
        if context['tables_context']:
            lines.append("RELEVANT TABLE SCHEMAS:")
            for table in context['tables_context']:
                lines.append(f"\nTable: {table['table_name']} ({table['row_count']} rows)")
                lines.append("Columns:")
                for col in table['columns']:
                    pk_marker = " [PRIMARY KEY]" if col.get('primary_key') else ""
                    nullable = "NULL" if col['nullable'] else "NOT NULL"
                    lines.append(f"  - {col['name']}: {col['type']} {nullable}{pk_marker}")
                
                if table['foreign_keys']:
                    lines.append("Foreign Keys:")
                    for fk in table['foreign_keys']:
                        lines.append(f"  - {fk['column']} → {fk['references_table']}.{fk['references_column']}")
                
                if table['sample_data']:
                    lines.append(f"Sample Data (first {len(table['sample_data'])} rows):")
                    for i, row in enumerate(table['sample_data'], 1):
                        lines.append(f"  {i}. {row}")
        
        return "\n".join(lines)
    
    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def delete_context_file(self, filepath: str) -> bool:
        """Delete a specific context JSON file.
        
        Args:
            filepath: Path to JSON file to delete
            
        Returns:
            True if file was deleted, False otherwise
        """
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                print(f"[Cleanup] Deleted context file: {os.path.basename(filepath)}")
                return True
            return False
        except Exception as e:
            print(f"[Error] Failed to delete context file {filepath}: {e}")
            return False
    
    def cleanup_temp_files(self, older_than_minutes: int = 60):
        """Clean up old temporary JSON files.
        
        Args:
            older_than_minutes: Delete files older than this many minutes
        """
        import time
        from datetime import datetime, timedelta
        
        cutoff_time = time.time() - (older_than_minutes * 60)
        
        deleted_count = 0
        for filename in os.listdir(self.temp_json_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.temp_json_dir, filename)
                if os.path.getmtime(filepath) < cutoff_time:
                    if self.delete_context_file(filepath):
                        deleted_count += 1
        
        if deleted_count > 0:
            print(f"[Cleanup] Deleted {deleted_count} old context files")
    
    def __del__(self):
        """Cleanup on deletion."""
        if hasattr(self, 'executor'):
            self.executor.disconnect()
