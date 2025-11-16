"""SQLGenerator class to convert natural language to SQL using GenAI or Groq API."""
import os
import re
from typing import Optional
from google import genai


class SQLGenerator:
    """Generate SQL queries from natural language using GenAI or Groq API."""
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, 
                 word_limit: Optional[int] = None, provider: Optional[str] = None):
        """Initialize SQL Generator.
        
        Args:
            api_key: API key (defaults to GENAI_API_KEY or GROQ_API_KEY env var based on provider)
            model: Model name (defaults to GENAI_MODEL or GROQ_MODEL env var)
            word_limit: Max words in SQL output (defaults to SQL_WORD_LIMIT env var or 100)
            provider: 'gemini' or 'groq' (defaults to 'gemini')
        """
        self.provider = provider or os.getenv("AI_PROVIDER", "gemini").lower()
        self.word_limit = word_limit or int(os.getenv("SQL_WORD_LIMIT", "100"))
        
        # Set API key and model based on provider
        if self.provider == "groq":
            self.api_key = api_key or os.getenv("GROQ_API_KEY", "YOUR_API_KEY_HERE")
            self.model = model or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        else:  # gemini (default)
            self.api_key = api_key or os.getenv("GENAI_API_KEY", "YOUR_API_KEY_HERE")
            self.model = model or os.getenv("GENAI_MODEL", "gemini-2.5-flash")
        
        self.test_mode = (self.api_key == "YOUR_API_KEY_HERE")
        
        if not self.test_mode:
            try:
                if self.provider == "groq":
                    from groq import Groq
                    self.client = Groq(api_key=self.api_key)
                else:
                    self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                raise RuntimeError(f"Could not initialize {self.provider} client: {e}")
        else:
            self.client = None
    
    def _extract_sql(self, text: str) -> str:
        """Extract SQL from the model output.
        
        Preference order:
          1. Content inside ``` or ```sql fences
          2. Content starting from a common SQL keyword
          3. Fallback to entire text
        """
        # 1) fenced code blocks
        m = re.search(r"```(?:sql)?\n?(.*?)```", text, re.S | re.I)
        if m:
            return m.group(1).strip()
        
        # 2) look for SQL starting keyword
        m = re.search(r"(CREATE|SELECT|INSERT|UPDATE|DELETE|WITH|ALTER|DROP)\b[\s\S]*", text, re.I)
        if m:
            return m.group(0).strip()
        
        # 3) fallback
        return text.strip()
    
    def _enforce_word_limit(self, text: str) -> str:
        """Truncate text to word limit."""
        words = text.split()
        if len(words) <= self.word_limit:
            return text
        return " ".join(words[:self.word_limit])
    
    def _call_api(self, prompt: str) -> str:
        """Call GenAI/Groq API or return simulated response in test mode."""
        if self.test_mode:
            # Simulated response for testing
            return (
                "CREATE TABLE users ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "name TEXT NOT NULL, "
                "email TEXT UNIQUE NOT NULL, "
                "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ");"
            )
        
        try:
            if self.provider == "groq":
                # Groq API call
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a SQL generator for SQLite. Respond ONLY with SQL code and nothing else."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1,
                    max_tokens=1024
                )
                return response.choices[0].message.content
            else:
                # Google Gemini API call
                response = self.client.models.generate_content(
                    model=self.model, 
                    contents=prompt
                )
                text = getattr(response, "text", None)
                if text is None:
                    text = str(response)
                return text
        except Exception as e:
            raise RuntimeError(f"{self.provider} API call error: {e}")
    
    def generate_sql(self, natural_language_query: str, context: Optional[str] = None) -> str:
        """Convert natural language to SQL with optional database context.
        
        Args:
            natural_language_query: User's question in natural language
            context: Optional database context (schemas, tables, etc.) to improve generation
            
        Returns:
            Generated SQL query string (cleaned and word-limited)
        """
        instruction = (
            f"You are a SQL generator for SQLite. Respond ONLY with SQL code and nothing else. "
            f"Do NOT include explanations, comments, or markdown fences. "
            f"Limit to at most {self.word_limit} words."
        )
        
        # Build prompt with context if provided
        if context:
            full_prompt = f"{instruction}\n\n{context}\n\nUser request: {natural_language_query}"
        else:
            full_prompt = f"{instruction}\n\nUser request: {natural_language_query}"
        
        response_text = self._call_api(full_prompt)
        sql = self._extract_sql(response_text)
        sql_limited = self._enforce_word_limit(sql)
        
        return sql_limited
    
    def generate_sql_with_context_dict(self, natural_language_query: str, 
                                       context_dict: Optional[dict] = None) -> str:
        """Convert natural language to SQL using context dictionary.
        
        Args:
            natural_language_query: User's question in natural language
            context_dict: Optional context dictionary from DatabaseRetriever
            
        Returns:
            Generated SQL query string (cleaned and word-limited)
        """
        if context_dict:
            # Import here to avoid circular dependency
            from retrieval import DatabaseRetriever
            # Create a dummy retriever just to use the formatting method
            # (this is a static-like operation, doesn't need actual DB connection)
            context_str = self._format_context_dict(context_dict)
            return self.generate_sql(natural_language_query, context_str)
        else:
            return self.generate_sql(natural_language_query)
    
    def _format_context_dict(self, context: dict) -> str:
        """Format context dictionary as string for prompt.
        
        Args:
            context: Context dictionary
            
        Returns:
            Formatted string
        """
        lines = ["DATABASE CONTEXT:"]
        
        if 'database' in context:
            lines.append(f"Available Tables: {', '.join(context['database'].get('all_tables', []))}")
        
        if 'intent' in context:
            lines.append(f"Detected Intent: {context['intent']}")
        
        if 'tables_context' in context:
            lines.append("\nRELEVANT SCHEMAS:")
            for table in context['tables_context']:
                lines.append(f"\nTable: {table['table_name']}")
                lines.append("Columns:")
                for col in table['columns']:
                    pk = " [PK]" if col.get('primary_key') else ""
                    lines.append(f"  - {col['name']}: {col['type']}{pk}")
        
        return "\n".join(lines)


def main():
    """Demo: generate SQL from a sample natural language query."""
    generator = SQLGenerator()
    user_query = "Create a users table with id, name, email, and created_at timestamp"
    sql = generator.generate_sql(user_query)
    print(sql)


if __name__ == "__main__":
    main()