"""Setup script to ensure example.db has test data."""
from operations import SQLExecutor

executor = SQLExecutor("example.db")

print("Setting up example database with test data...")
print("=" * 60)

# Create users table if not exists
print("\n1. Creating users table...")
result = executor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
print(f"   Result: {'✓ Success' if result['success'] else '✗ Failed: ' + result.get('error', '')}")

# Check if table is empty
count_result = executor.execute("SELECT COUNT(*) as count FROM users")
current_count = count_result['rows'][0]['count'] if count_result['success'] else 0

print(f"\n2. Current users count: {current_count}")

# Insert sample data if empty
if current_count == 0:
    print("\n3. Inserting sample data...")
    
    users = [
        ("Alice Johnson", "alice@example.com"),
        ("Bob Smith", "bob@example.com"),
        ("Charlie Brown", "charlie@example.com")
    ]
    
    for name, email in users:
        result = executor.execute(
            "INSERT INTO users (name, email) VALUES (?, ?)",
            (name, email)
        )
        status = "✓" if result['success'] else "✗"
        print(f"   {status} {name} ({email})")
else:
    print("\n3. Table already has data, skipping insert.")

# Verify data
print("\n4. Verifying data...")
result = executor.execute("SELECT * FROM users")
if result['success']:
    print(f"   Found {len(result['rows'])} users:")
    for user in result['rows']:
        print(f"     - ID {user['id']}: {user['name']} ({user['email']})")
else:
    print(f"   Error: {result.get('error')}")

# Create products table for more examples
print("\n5. Creating products table...")
result = executor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        stock INTEGER DEFAULT 0
    )
""")
print(f"   Result: {'✓ Success' if result['success'] else '✗ Failed: ' + result.get('error', '')}")

# Check products count
count_result = executor.execute("SELECT COUNT(*) as count FROM products")
product_count = count_result['rows'][0]['count'] if count_result['success'] else 0

if product_count == 0:
    print("\n6. Inserting sample products...")
    products = [
        ("Laptop", 999.99, 10),
        ("Mouse", 29.99, 50),
        ("Keyboard", 79.99, 30),
        ("Monitor", 299.99, 15),
        ("Headphones", 149.99, 25)
    ]
    
    for name, price, stock in products:
        result = executor.execute(
            "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
            (name, price, stock)
        )
        status = "✓" if result['success'] else "✗"
        print(f"   {status} {name} (${price}, stock: {stock})")

executor.disconnect()

print("\n" + "=" * 60)
print("✓ Database setup complete!")
print("=" * 60)
print("\nYou can now use the web UI to query:")
print("  - 'Show all users'")
print("  - 'Find products under $100'")
print("  - 'List products sorted by price'")
print("  - etc.")
