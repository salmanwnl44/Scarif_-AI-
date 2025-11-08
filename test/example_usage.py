"""Example: Using SQLGenerator and SQLExecutor classes programmatically.

This demonstrates how to use the OOP classes from anywhere in your code.
"""
from dotenv import load_dotenv
from model import SQLGenerator
from operations import SQLExecutor

# Load environment variables
load_dotenv()

def example_usage():
    """Example of programmatic usage."""
    
    # Initialize components
    sql_gen = SQLGenerator()
    sql_exec = SQLExecutor("example.db")
    
    # Example 1: Create and execute a query in one flow
    print("Example 1: Create table")
    print("-" * 40)
    question = "Create a products table with id, name, price, and stock"
    sql = sql_gen.generate_sql(question)
    print(f"Question: {question}")
    print(f"Generated SQL: {sql}")
    
    result = sql_exec.execute(sql)
    print(f"Result: {'Success' if result['success'] else 'Failed'}")
    if not result['success']:
        print(f"Error: {result.get('error')}")
    print()
    
    # Example 2: Insert multiple items
    print("Example 2: Insert data")
    print("-" * 40)
    items = [
        "Insert product: Laptop, price 999.99, stock 10",
        "Insert product: Mouse, price 29.99, stock 50",
        "Insert product: Keyboard, price 79.99, stock 30"
    ]
    
    for item in items:
        sql = sql_gen.generate_sql(item)
        result = sql_exec.execute(sql)
        print(f"✓ {item}")
    print()
    
    # Example 3: Query and display results
    print("Example 3: Query data")
    print("-" * 40)
    question = "Show all products ordered by price"
    sql = sql_gen.generate_sql(question)
    print(f"Question: {question}")
    print(f"Generated SQL: {sql}")
    
    result = sql_exec.execute(sql)
    if result['success'] and result['rows']:
        print(f"\nFound {len(result['rows'])} product(s):")
        for row in result['rows']:
            print(f"  - {row}")
    print()
    
    # Example 4: Use context manager
    print("Example 4: Using context manager")
    print("-" * 40)
    with SQLExecutor("example.db") as executor:
        tables = executor.get_tables()
        print(f"Tables in database: {tables}")
        
        for table in tables:
            if table != 'sqlite_sequence':
                schema = executor.get_table_schema(table)
                print(f"\nSchema for '{table}':")
                for col in schema:
                    print(f"  {col['name']}: {col['type']}")
    
    # Cleanup
    sql_exec.disconnect()
    
    print("\n" + "=" * 40)
    print("Examples completed!")
    print("=" * 40)

if __name__ == "__main__":
    example_usage()
