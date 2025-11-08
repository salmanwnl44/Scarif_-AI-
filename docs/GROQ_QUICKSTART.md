# Groq API Quickstart

Get up and running with the Groq API in a few minutes. This page shows how to create an API key, set it in your environment, and perform a first chat completion from Python and JavaScript.

> Note: This guide assumes you already have a Python or Node.js environment available. If you plan to use the Groq Python library, use a virtualenv.

---

## 1. Create an API Key

Visit GroqCloud (your Groq dashboard) to create an API key for your account. Copy the key somewhere safe. If you don't have a Groq account yet, follow the signup flow on the GroqCloud site.

> Example (placeholder): https://cloud.groq.ai


## 2. Set up your API Key (recommended)

It's best practice to store your API key in an environment variable so you don't hard-code secrets in your codebase.

- On macOS / Linux / WSL / PowerShell (POSIX style):

```powershell
# bash / zsh / macOS / WSL
export GROQ_API_KEY=<your-api-key-here>

# Windows PowerShell (temporary for session)
$env:GROQ_API_KEY = "<your-api-key-here>"
```

- Persisting permanently on Windows (PowerShell) — set in System Environment Variables or use your shell profile.


## 3. Python — install and a first chat completion

Install the Groq Python library (official):

```powershell
pip install groq
```

Then run a short Python example (uses the `GROQ_API_KEY` environment variable):

```python
import os
from groq import Groq

client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
)

chat_completion = client.chat.completions.create(
    messages=[
        {"role": "user", "content": "Explain the importance of fast language models"}
    ],
    model="llama-3.3-70b-versatile",
)

print(chat_completion.choices[0].message.content)
```

Notes:
- Replace `llama-3.3-70b-versatile` with the Groq model you intend to use.
- The example above uses the Groq Python SDK as shown in Groq's quickstart; consult the Groq docs if your account requires a different client object.


## 4. JavaScript / AI SDK

Groq can also be used through the AI SDK or other JS tools. Example using the AI SDK provider:

1. Install:

```bash
pnpm add ai @ai-sdk/groq
```

2. Example usage:

```javascript
import { groq } from '@ai-sdk/groq';
import { generateText } from 'ai';

const { text } = await generateText({
  model: groq('llama-3.3-70b-versatile'),
  prompt: 'Write a vegetarian lasagna recipe for 4 people.',
});

console.log(text);
```

The AI SDK will look for `GROQ_API_KEY` in your environment by default.


## 5. Troubleshooting & tips

- If you see DNS or connection errors (for example: `Failed to resolve 'api.groq.ai'`), check your network, DNS, proxy, and firewall settings. Try the diagnostic commands in the main repo README or run `nslookup api.groq.ai` / `Test-NetConnection -ComputerName api.groq.ai -Port 443` (PowerShell).
- If your environment requires a proxy, set `HTTP_PROXY` / `HTTPS_PROXY` env vars or configure your environment's proxy settings.
- If you're behind a corporate firewall, your IT team may need to allow traffic to Groq's API endpoints.


## 6. Next steps

- Explore the Playground on GroqCloud to test prompts and models in the browser.
- Join the GroqCloud developer community for tips and sample projects.
- Check the Groq API docs for advanced options (temperature, max tokens, streaming, etc.).

---

If you'd like, I can add a short example to the repo that calls Groq from the `model.py` path (optional). I can also add a UI field in the web app to set the `GROQ_API_KEY` at runtime for quick testing.
