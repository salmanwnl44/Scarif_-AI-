"""Quick debug script to test SQL generation and execution."""
from dotenv import load_dotenv
from model import SQLGenerator
from operations import SQLExecutor
from retrieval import DatabaseRetriever

load_dotenv()

# Initialize
generator = SQLGenerator()
executor = SQLExecutor("example.db")
retriever = DatabaseRetriever("example.db")

# Test query
test_query = "Show all users"

print(f"Testing query: {test_query}")
print("=" * 60)

# Generate SQL with context
context, json_path = retriever.retrieve_and_save(test_query)
context_str = retriever.format_context_for_prompt(context)

print("Context extracted:")
print(f"  Intent: {context['intent']}")
print(f"  Tables: {context['mentioned_tables']}")
print()

# Generate SQL
sql = generator.generate_sql(test_query, context_str)
print(f"Generated SQL:")
print(f"  {sql}")
print()

# Try to execute
print("Attempting to execute...")
result = executor.execute(sql)

print(f"Result:")
print(f"  Success: {result['success']}")
if result['success']:
    print(f"  Row count: {result['rowcount']}")
    print(f"  Rows: {result.get('rows', [])}")
else:
    print(f"  Error: {result.get('error')}")
