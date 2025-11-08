"""Demo: Retrieval Layer - Context-Aware SQL Generation

This demonstrates the complete flow:
1. User provides natural language prompt
2. DatabaseRetriever extracts relevant context from database
3. Context is saved as temporary JSON
4. SQLGenerator uses context to generate better SQL
5. SQLExecutor runs the SQL
"""
import os
from dotenv import load_dotenv
from retrieval import DatabaseRetriever
from model import SQLGenerator
from operations import SQLExecutor
import json

load_dotenv()


def setup_sample_database():
    """Create a sample database with multiple tables for demonstration."""
    db_path = "demo_context.db"
    executor = SQLExecutor(db_path)
    
    # Create users table
    executor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create products table
    executor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            category TEXT
        )
    """)
    
    # Create orders table with foreign key
    executor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    
    # Insert sample data
    executor.execute("INSERT OR IGNORE INTO users (name, email) VALUES ('Alice', 'alice@example.com')")
    executor.execute("INSERT OR IGNORE INTO users (name, email) VALUES ('Bob', 'bob@example.com')")
    
    executor.execute("INSERT OR IGNORE INTO products (name, price, stock, category) VALUES ('Laptop', 999.99, 10, 'Electronics')")
    executor.execute("INSERT OR IGNORE INTO products (name, price, stock, category) VALUES ('Mouse', 29.99, 50, 'Electronics')")
    executor.execute("INSERT OR IGNORE INTO products (name, price, stock, category) VALUES ('Desk', 299.99, 5, 'Furniture')")
    
    executor.disconnect()
    print(f"✓ Sample database created: {db_path}")
    return db_path


def demo_retrieval_flow():
    """Demonstrate the complete retrieval and generation flow."""
    print("=" * 70)
    print("RETRIEVAL LAYER DEMO - Context-Aware SQL Generation")
    print("=" * 70)
    
    # Setup
    db_path = setup_sample_database()
    retriever = DatabaseRetriever(db_path, temp_json_dir="./temp")
    generator = SQLGenerator()
    executor = SQLExecutor(db_path)
    
    print(f"\n✓ Components initialized")
    print(f"  Database: {db_path}")
    print(f"  Temp JSON directory: ./temp")
    print(f"  AI Model: {generator.model} (Test Mode: {generator.test_mode})")
    
    # Test Cases
    test_prompts = [
        "Show all users with their email addresses",
        "Find products in Electronics category with price less than 100",
        "Get total orders for each user",
        "Insert a new product: Keyboard, price 79.99, stock 30, category Electronics"
    ]
    
    for i, prompt in enumerate(test_prompts, 1):
        print("\n" + "=" * 70)
        print(f"TEST {i}: {prompt}")
        print("=" * 70)
        
        # Step 1: Create context from prompt
        print(f"\n[Step 1/5] Extracting database context...")
        context, json_path = retriever.retrieve_and_save(prompt)
        
        print(f"✓ Context extracted and saved to: {json_path}")
        print(f"  - Intent: {context['intent']}")
        print(f"  - Mentioned tables: {context['mentioned_tables']}")
        print(f"  - Context tables: {[t['table_name'] for t in context['tables_context']]}")
        
        # Step 2: Display the context JSON
        print(f"\n[Step 2/5] Context JSON preview:")
        print(json.dumps({
            'prompt': context['prompt'],
            'intent': context['intent'],
            'tables': [t['table_name'] for t in context['tables_context']],
            'schema_columns': {
                t['table_name']: [c['name'] for c in t['columns']] 
                for t in context['tables_context']
            }
        }, indent=2))
        
        # Step 3: Format context for AI prompt
        print(f"\n[Step 3/5] Formatting context for AI...")
        context_str = retriever.format_context_for_prompt(context)
        print("Context formatted (first 300 chars):")
        print(context_str[:300] + "...")
        
        # Step 4: Generate SQL with context
        print(f"\n[Step 4/5] Generating SQL with context...")
        sql = generator.generate_sql(prompt, context_str)
        print(f"Generated SQL:")
        print(f"  {sql}")
        
        # Step 5: Execute SQL (with confirmation for INSERT/UPDATE/DELETE)
        if context['intent'] in ['INSERT', 'UPDATE', 'DELETE']:
            print(f"\n[Step 5/5] SQL would modify data. Skipping execution in demo.")
            print(f"  (In real app, user would confirm before execution)")
        else:
            print(f"\n[Step 5/5] Executing SQL...")
            result = executor.execute(sql)
            
            if result['success']:
                print(f"✓ Success! Found {len(result['rows'])} row(s)")
                if result['rows']:
                    for j, row in enumerate(result['rows'][:3], 1):
                        print(f"  {j}. {dict(row)}")
                    if len(result['rows']) > 3:
                        print(f"  ... ({len(result['rows']) - 3} more rows)")
            else:
                print(f"✗ Error: {result.get('error')}")
        
        print()
    
    # Cleanup
    executor.disconnect()
    
    # Show temp directory contents
    print("\n" + "=" * 70)
    print("TEMP JSON FILES CREATED:")
    print("=" * 70)
    temp_files = os.listdir("./temp")
    for filename in temp_files:
        if filename.endswith('.json'):
            filepath = os.path.join("./temp", filename)
            size = os.path.getsize(filepath)
            print(f"  - {filename} ({size} bytes)")
    
    print(f"\n✓ Demo complete! Check ./temp/ directory for generated JSON files.")


def demo_context_comparison():
    """Compare SQL generation with and without context."""
    print("\n" + "=" * 70)
    print("BONUS: Context vs No-Context Comparison")
    print("=" * 70)
    
    db_path = "demo_context.db"
    retriever = DatabaseRetriever(db_path)
    generator = SQLGenerator()
    
    prompt = "Show user orders with product names"
    
    print(f"\nPrompt: {prompt}\n")
    
    # Without context
    print("[Without Context]")
    sql_no_context = generator.generate_sql(prompt)
    print(f"Generated SQL: {sql_no_context}")
    
    # With context
    print("\n[With Context]")
    context, _ = retriever.retrieve_and_save(prompt)
    context_str = retriever.format_context_for_prompt(context)
    sql_with_context = generator.generate_sql(prompt, context_str)
    print(f"Generated SQL: {sql_with_context}")
    
    print("\n✓ Notice how context helps generate more accurate SQL with proper table/column names!")


if __name__ == "__main__":
    demo_retrieval_flow()
    demo_context_comparison()
