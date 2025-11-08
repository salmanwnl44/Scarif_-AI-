
"""Main application: Natural Language → SQL → SQLite Execution.

This module demonstrates the complete flow:
1. User provides a natural language question
2. DatabaseRetriever extracts context (optional)
3. SQLGenerator converts it to SQL using GenAI API (with context)
4. SQLExecutor runs the SQL on SQLite database
"""
import os
from dotenv import load_dotenv
from model import SQLGenerator
from operations import SQLExecutor
from retrieval import DatabaseRetriever


# Load environment variables from .env file
load_dotenv()


def main():
    """Main application entry point."""
    # Configuration from .env
    db_path = os.getenv("DATABASE_PATH", "example.db")
    use_context = os.getenv("USE_CONTEXT_RETRIEVAL", "true").lower() == "true"
    
    # Initialize components
    sql_generator = SQLGenerator()
    sql_executor = SQLExecutor(db_path)
    db_retriever = DatabaseRetriever(db_path) if use_context else None
    
    print("=" * 60)
    print("SQL AI Assistant - Natural Language to SQL Execution")
    print("=" * 60)
    print(f"Database: {db_path}")
    print(f"Model: {sql_generator.model}")
    print(f"Test Mode: {sql_generator.test_mode}")
    print(f"Context Retrieval: {'Enabled' if use_context else 'Disabled'}")
    print("=" * 60)
    print()
    
    # Interactive loop
    while True:
        print("\nOptions:")
        print("  1. Execute natural language query")
        print("  2. List all tables")
        print("  3. View table schema")
        print("  4. Exit")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == "1":
            # Natural language query flow
            nl_query = input("\nEnter your question in natural language:\n> ").strip()
            if not nl_query:
                print("Empty query. Please try again.")
                continue
            
            try:
                # Optional: Extract context
                context_str = None
                context_filepath = None
                if use_context and db_retriever:
                    print(f"\n[1/3] Extracting database context...")
                    context, context_filepath = db_retriever.retrieve_and_save(nl_query)
                    context_str = db_retriever.format_context_for_prompt(context)
                    print(f"  ✓ Context extracted (Intent: {context['intent']})")
                    print(f"  ✓ Relevant tables: {', '.join([t['table_name'] for t in context['tables_context']])}")
                
                # Generate SQL from natural language
                step_num = 2 if use_context else 1
                total_steps = 3 if use_context else 2
                print(f"\n[{step_num}/{total_steps}] Generating SQL from your question...")
                sql = sql_generator.generate_sql(nl_query, context_str)
                print(f"\n[Generated SQL]")
                print(f"  {sql}")
                
                # Delete context file after sending to AI
                if context_filepath and db_retriever:
                    db_retriever.delete_context_file(context_filepath)
                
                # Ask for confirmation
                confirm = input("\nExecute this SQL? (y/n): ").strip().lower()
                if confirm != 'y':
                    print("Cancelled.")
                    continue
                
                # Execute SQL
                step_num = 3 if use_context else 2
                print(f"\n[{step_num}/{total_steps}] Executing SQL on database...")
                result = sql_executor.execute(sql)
                
                if result['success']:
                    print(f"\n✓ Success!")
                    if result.get('message'):
                        print(f"  {result['message']}")
                    if result['rows']:
                        print(f"\n  Results ({len(result['rows'])} row(s)):")
                        for i, row in enumerate(result['rows'], 1):
                            print(f"    {i}. {dict(row)}")
                else:
                    print(f"\n✗ Error: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"\n✗ Error: {e}")
                # Clean up context file if it exists
                if 'context_filepath' in locals() and context_filepath and db_retriever:
                    try:
                        db_retriever.delete_context_file(context_filepath)
                    except:
                        pass
        
        elif choice == "2":
            # List tables
            try:
                tables = sql_executor.get_tables()
                if tables:
                    print(f"\nTables in database ({len(tables)}):")
                    for table in tables:
                        print(f"  - {table}")
                else:
                    print("\nNo tables found in database.")
            except Exception as e:
                print(f"\n✗ Error: {e}")
        
        elif choice == "3":
            # View table schema
            table_name = input("\nEnter table name: ").strip()
            if not table_name:
                print("Empty table name.")
                continue
            
            try:
                schema = sql_executor.get_table_schema(table_name)
                if schema:
                    print(f"\nSchema for table '{table_name}':")
                    for col in schema:
                        print(f"  - {col['name']} ({col['type']}){' PRIMARY KEY' if col['pk'] else ''}{' NOT NULL' if col['notnull'] else ''}")
                else:
                    print(f"\nTable '{table_name}' not found or has no schema.")
            except Exception as e:
                print(f"\n✗ Error: {e}")
        
        elif choice == "4":
            # Exit
            print("\nGoodbye!")
            sql_executor.disconnect()
            break
        
        else:
            print("\nInvalid choice. Please try again.")


if __name__ == "__main__":
    main()
