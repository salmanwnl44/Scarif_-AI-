# Multi-Provider AI Support Guide

## Overview
The SQL AI Assistant now supports multiple AI providers for SQL generation:
- **Google Gemini** (default)
- **Groq** (high-performance LLM inference)

## Configuration

### Environment Variables (.env)
```env
# AI Provider Configuration
AI_PROVIDER=groq          # Choose: 'gemini' or 'groq'

# Google Gemini Configuration
GENAI_API_KEY=your_google_api_key_here
GENAI_MODEL=gemini-2.5-flash

# Groq Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# SQL Generation Settings
SQL_WORD_LIMIT=100
```

## Available Models

### Google Gemini
- `gemini-2.5-flash` ⭐ (recommended, fastest)
- `gemini-2.0-flash`
- `gemini-1.5-pro`

### Groq - Production Models
**Recommended for production use:**
- `llama-3.3-70b-versatile` ⭐ (best quality, 280 T/s)
- `llama-3.1-8b-instant` (ultra-fast, 560 T/s)
- `openai/gpt-oss-120b` (120B params, 500 T/s)
- `openai/gpt-oss-20b` (1000 T/s)

### Groq - AI Systems (Agents with Tools)
**Compound systems with built-in web search and code execution:**
- `groq/compound` ⭐ (full featured, 450 T/s)
- `groq/compound-mini` (lightweight, 450 T/s)

### Groq - Preview Models
**Latest models (may be discontinued):**
- `meta-llama/llama-4-maverick-17b-128e-instruct` (600 T/s)
- `meta-llama/llama-4-scout-17b-16e-instruct` (750 T/s)
- `moonshotai/kimi-k2-instruct-0905` (262K context, 200 T/s)
- `openai/gpt-oss-safeguard-20b` (safety-focused, 1000 T/s)
- `qwen/qwen3-32b` (40K output, 400 T/s)

### Groq - Safety & Moderation
**Content safety and moderation:**
- `meta-llama/llama-guard-4-12b` (1200 T/s)

### Groq - Other Models
- `mixtral-8x7b-32768` (32K context)
- `gemma2-9b-it` (Google's open model)
- `gemma-7b-it`

> **T/s** = Tokens per second
> 
> **⭐ Recommended Models:**
> - For SQL generation: `llama-3.3-70b-versatile` or `openai/gpt-oss-120b`
> - For speed: `llama-3.1-8b-instant` or `openai/gpt-oss-20b`
> - For AI agents: `groq/compound`

## Using the Web UI

### Provider Switching
1. Open the web interface at http://localhost:5000
2. Look for the **AI Assistant** panel on the right
3. Use the **AI Provider** dropdown to select between Google Gemini and Groq
4. Use the **Model** dropdown to select a specific model
5. Changes are applied immediately

### Features
- **Real-time switching**: No server restart required
- **Persistent settings**: Provider/model preferences saved to .env
- **Visual feedback**: Success notifications on provider switch
- **Model filtering**: Only shows models available for selected provider

## Programmatic Usage

### Python Code
```python
from model import SQLGenerator

# Use Groq
generator = SQLGenerator(provider='groq', model='llama-3.3-70b-versatile')
sql = generator.generate_sql("Show all users")

# Use Google Gemini
generator = SQLGenerator(provider='gemini', model='gemini-2.5-flash')
sql = generator.generate_sql("Count orders by status")
```

## API Endpoints

### GET /api/providers
Get list of available providers and current selection.

**Response:**
```json
{
  "success": true,
  "providers": [
    {
      "id": "gemini",
      "name": "Google Gemini",
      "models": ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"],
      "is_active": false
    },
    {
      "id": "groq",
      "name": "Groq",
      "models": ["llama-3.3-70b-versatile", "llama-3.1-70b-versatile", "mixtral-8x7b-32768"],
      "is_active": true
    }
  ],
  "current_provider": "groq",
  "current_model": "llama-3.3-70b-versatile"
}
```

### POST /api/switch-provider
Switch AI provider and model.

**Request:**
```json
{
  "provider": "groq",
  "model": "llama-3.3-70b-versatile"
}
```

**Response:**
```json
{
  "success": true,
  "provider": "groq",
  "model": "llama-3.3-70b-versatile",
  "message": "Switched to GROQ provider"
}
```

## Installation

### Install Groq Package
```bash
pip install groq
```

Or update requirements:
```bash
pip install -r requirements.txt
```

## Performance Comparison

| Provider | Model | Speed | Quality | Cost |
|----------|-------|-------|---------|------|
| Google Gemini | gemini-2.5-flash | Very Fast | Excellent | Low |
| Groq | llama-3.3-70b-versatile | Ultra Fast | Excellent | Very Low |

**Recommendation**: Use Groq's `llama-3.3-70b-versatile` for best performance and quality.

## Troubleshooting

### Provider Not Switching
- Check `.env` file has valid API keys for both providers
- Verify API keys are not expired or invalid
- Check browser console for JavaScript errors
- Restart server after .env changes

### Model Not Available
- Ensure selected model exists for the provider
- Check Groq/Google API documentation for latest model names
- Update `providerModels` in script.js if needed

### API Errors
- **401 Unauthorized**: Invalid API key
- **429 Too Many Requests**: Rate limit exceeded
- **503 Service Unavailable**: Provider service down

## Code Changes Summary

### Files Modified
1. **model.py**: Added multi-provider support with Groq client
2. **web/app.py**: Added `/api/providers` and `/api/switch-provider` endpoints
3. **web/templates/index.html**: Added provider/model dropdowns
4. **web/static/script.js**: Added provider switching UI logic
5. **requirements.txt**: Added `groq>=0.4.0` dependency
6. **.env**: Added `AI_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL` variables

### Key Features
- ✅ Runtime provider switching (no restart needed)
- ✅ Model selection per provider
- ✅ Settings persistence to .env file
- ✅ RESTful API endpoints
- ✅ Web UI integration
- ✅ Error handling and notifications

## Next Steps
- Add more providers (Anthropic Claude, OpenAI, etc.)
- Add usage tracking per provider
- Add cost comparison dashboard
- Add model performance metrics
