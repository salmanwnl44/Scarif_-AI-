import importlib
import json
mapping = {
    "google-genai": ["google.genai", "genai", "google_genai"],
    "python-dotenv": ["dotenv"],
    "Flask": ["flask"],
    "Flask-SocketIO": ["flask_socketio"],
    "python-socketio": ["socketio"],
    "eventlet": ["eventlet"]
}
results = {}
for pkg, names in mapping.items():
    ok = False
    last_exc = None
    for name in names:
        try:
            mod = importlib.import_module(name)
            ver = getattr(mod, "__version__", None)
            results[pkg] = {"import_name": name, "ok": True, "version": ver}
            ok = True
            break
        except Exception as e:
            last_exc = e
    if not ok:
        results[pkg] = {"ok": False, "error": str(last_exc)}

print(json.dumps(results, indent=2))
