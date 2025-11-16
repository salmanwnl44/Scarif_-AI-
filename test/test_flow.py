"""Quick test of the Natural Language → SQL → Execution flow."""
from dotenv import load_dotenv
from model import SQLGenerator
from operations import SQLExecutor
import os

load_dotenv()

def test_flow():
    """Test the complete flow."""
    print("=" * 60)
    print("Testing Natural Language → SQL → Execution Flow")
    print("=" * 60)
    
    # Initialize
    db_path = "test_example.db"
    generator = SQLGenerator()
    executor = SQLExecutor(db_path)
    
    print(f"\n✓ SQLGenerator initialized (Test Mode: {generator.test_mode})")
    print(f"✓ SQLExecutor initialized (DB: {db_path})")
    
    # Test 1: Create table
    print("\n" + "=" * 60)
    print("Test 1: Create a table")
    print("=" * 60)
    nl_query = "Create a users table with id, name, email, and created_at timestamp"
    print(f"Natural Language: {nl_query}")
    
    sql = generator.generate_sql(nl_query)
    print(f"\nGenerated SQL:\n  {sql}")
    
    result = executor.execute(sql)
    if result['success']:
        print(f"\n✓ Table created successfully")
    else:
        print(f"\n✗ Error: {result.get('error')}")
    
    # Test 2: Insert data
    print("\n" + "=" * 60)
    print("Test 2: Insert data")
    print("=" * 60)
    nl_query = "Insert a user with name John Doe and email john@example.com"
    print(f"Natural Language: {nl_query}")
    
    sql = generator.generate_sql(nl_query)
    print(f"\nGenerated SQL:\n  {sql}")
    
    result = executor.execute(sql)
    if result['success']:
        print(f"\n✓ Data inserted: {result.get('message')}")
    else:
        print(f"\n✗ Error: {result.get('error')}")
    
    # Test 3: Query data
    print("\n" + "=" * 60)
    print("Test 3: Query data")
    print("=" * 60)
    nl_query = "Show all users"
    print(f"Natural Language: {nl_query}")
    
    sql = generator.generate_sql(nl_query)
    print(f"\nGenerated SQL:\n  {sql}")
    
    result = executor.execute(sql)
    if result['success']:
        print(f"\n✓ Query successful ({len(result['rows'])} row(s)):")
        for i, row in enumerate(result['rows'], 1):
            print(f"  {i}. {dict(row)}")
    else:
        print(f"\n✗ Error: {result.get('error')}")
    
    # Test 4: List tables
    print("\n" + "=" * 60)
    print("Test 4: List all tables")
    print("=" * 60)
    tables = executor.get_tables()
    print(f"Tables found: {tables}")
    
    # Test 5: View schema
    print("\n" + "=" * 60)
    print("Test 5: View table schema")
    print("=" * 60)
    if tables:
        table_name = tables[0]
        schema = executor.get_table_schema(table_name)
        print(f"Schema for '{table_name}':")
        for col in schema:
            print(f"  - {col['name']} ({col['type']}){' PRIMARY KEY' if col['pk'] else ''}{' NOT NULL' if col['notnull'] else ''}")
    
    # Cleanup
    executor.disconnect()
    
    print("\n" + "=" * 60)
    print("✓ All tests completed!")
    print("=" * 60)
    print(f"\nTest database created: {db_path}")
    print("To clean up, delete the test database file.")

if __name__ == "__main__":
    test_flow()
