# Test & Demo Files

This folder contains test scripts, demos, and utility files.

## Files

- **test_flow.py** - Automated test suite for the complete flow
- **debug_test.py** - Debugging utilities
- **demo_retrieval.py** - Demo of retrieval layer with context extraction
- **example_usage.py** - Programmatic usage examples
- **setup_db.py** - Database setup script with sample data

## Running Tests

From the project root:

```bash
python test/test_flow.py
```

## Running Demos

```bash
# Retrieval layer demo
python test/demo_retrieval.py

# Usage examples
python test/example_usage.py

# Setup sample database
python test/setup_db.py
```

## Purpose

These files demonstrate how to:
- Use the SQL AI classes programmatically
- Test the complete natural language → SQL → execution flow
- Set up databases with sample data
- Extract and use database context
