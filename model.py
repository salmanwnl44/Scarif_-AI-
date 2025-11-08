"""SQLGenerator class to convert natural language to SQL using GenAI API or Groq AI."""
import os
import re
from typing import Optional
from google import genai
import requests
from requests.exceptions import RequestException
import socket


class SQLGenerator:
    """Generate SQL queries from natural language using GenAI API or Groq AI.

    provider selection:
      - 'genai' (default): uses the google-genai client and GENAI_API_KEY / GENAI_MODEL
      - 'groq': uses Groq REST API with GROQ_API_KEY / GROQ_MODEL
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None,
                 word_limit: Optional[int] = None, provider: Optional[str] = None):
        """Initialize SQL Generator.

        Args:
            api_key: API key (provider-specific). If omitted, taken from env.
            model: Model name (provider-specific). If omitted, taken from env.
            word_limit: Max words in SQL output (defaults to SQL_WORD_LIMIT env var or 100)
            provider: 'genai' or 'groq'. Defaults to env AI_PROVIDER or 'genai'.
        """
        self.provider = (provider or os.getenv("AI_PROVIDER", "genai")).lower()

        # Provider-specific defaults
        if self.provider == "groq":
            self.api_key = api_key or os.getenv("GROQ_API_KEY", "YOUR_API_KEY_HERE")
            self.model = model or os.getenv("GROQ_MODEL", "groq-1")
        else:
            # default to genai
            self.api_key = api_key or os.getenv("GENAI_API_KEY", "YOUR_API_KEY_HERE")
            self.model = model or os.getenv("GENAI_MODEL", "gemini-2.5-flash")

        self.word_limit = word_limit or int(os.getenv("SQL_WORD_LIMIT", "100"))
        self.test_mode = (self.api_key == "YOUR_API_KEY_HERE")

        # Initialize client where applicable
        if not self.test_mode:
            if self.provider == "genai":
                try:
                    self.client = genai.Client(api_key=self.api_key)
                except Exception as e:
                    raise RuntimeError(f"Could not initialize GenAI client: {e}")
            else:
                # Groq uses HTTP calls; no SDK initialization here
                self.client = None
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
        """Call GenAI API or return simulated response in test mode."""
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
            if self.provider == "genai":
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )
                text = getattr(response, "text", None)
                if text is None:
                    text = str(response)
                return text

            elif self.provider == "groq":
                # Call Groq REST API. Default base is https://api.groq.ai but can be
                # overridden with the GROQ_API_BASE env var (helpful for debugging
                # DNS/proxy issues or private endpoints).
                groq_base = os.getenv("GROQ_API_BASE", "https://api.groq.ai")
                url = f"{groq_base.rstrip('/')}/v1/models/{self.model}/outputs"
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                payload = {"input": prompt}

                try:
                    resp = requests.post(url, json=payload, headers=headers, timeout=30)
                except RequestException as re:
                    # Provide a clearer, actionable error when DNS/connection fails
                    cause = re.__cause__
                    msg = str(re)
                    # Detect common name resolution failures
                    if isinstance(cause, socket.gaierror) or 'NameResolution' in msg or 'getaddrinfo' in msg:
                        raise RuntimeError(
                            "Could not resolve Groq API host. DNS/Network error when contacting Groq. "
                            "Check your network, DNS settings, firewall/proxy, or set the GROQ_API_BASE env var to a reachable host. "
                            f"Original error: {msg}"
                        )
                    else:
                        raise RuntimeError(f"Network error while calling Groq API: {msg}")

                if resp.status_code >= 400:
                    raise RuntimeError(f"Groq API error {resp.status_code}: {resp.text}")

                # Try to parse common response shapes
                try:
                    data = resp.json()
                except Exception:
                    return resp.text

                # Flexible extraction: check common keys
                if isinstance(data, dict):
                    if "output" in data:
                        return data["output"]
                    if "outputs" in data:
                        outputs = data["outputs"]
                        if isinstance(outputs, list):
                            parts = []
                            for o in outputs:
                                if isinstance(o, dict):
                                    parts.append(o.get("content") or o.get("text") or str(o))
                                else:
                                    parts.append(str(o))
                            return " ".join(parts)
                    return data.get("text") or data.get("value") or str(data)

                return str(data)
        except Exception as e:
            raise RuntimeError(f"API call error: {e}")
    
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