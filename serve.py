#!/usr/bin/env python
import http.server
import socketserver
import os
import sys

PORT = 8765

os.chdir(os.path.dirname(os.path.abspath(__file__)))

Handler = http.server.SimpleHTTPRequestHandler

try:
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        sys.stderr.write(f"Serving MMD Blindspot Explorer at http://localhost:{PORT}\n")
        sys.stderr.write("Press Ctrl+C to stop\n")
        sys.stderr.flush()
        httpd.serve_forever()
except KeyboardInterrupt:
    sys.stderr.write("\nStopped.\n")
except OSError as e:
    sys.stderr.write(f"Error: {e}\n")
    sys.stderr.write(f"Port {PORT} may already be in use. Try: lsof -i :{PORT}\n")
    sys.exit(1)
