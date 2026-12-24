"""Loopback demo and CLI. Workspace is selected at startup by the operator."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from engine import Index, Queue, ollama_select


def execute(request, team, db, model=None):
    queue = Queue(db, Index(team), team)
    try:
        key, action = request['id'], request['action']
        if action == 'submit':
            selector = (lambda q, docs: ollama_select(q, docs, model)) if model else None
            if not isinstance(request['text'], str):
                raise ValueError('Expected text')
            return queue.write(key, request['text'], selector=selector)
        if action in ('approve', 'reject'):
            return queue.write(key, approve=action == 'approve')
        if action == 'read':
            return queue.read(key)
        raise ValueError('Unknown action')
    finally:
        queue.db.close()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/':
            return self.send_error(404)
        self.respond(200, Path(__file__).with_name('index.html').read_bytes(), 'text/html')

    def respond(self, code, content, mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        host = '127.0.0.1:'+str(self.server.server_port)
        if (self.path != '/case' or self.headers.get('Host') != host or
            self.headers.get('Origin') != 'http://'+host or
            self.headers.get_content_type() != 'application/json'):
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 8192:
                raise ValueError('Invalid request size')
            args = self.server.options
            result = execute(json.loads(self.rfile.read(size)), args.team, args.db, args.model)
            self.respond(200, json.dumps(result).encode())
        except (ValueError, KeyError, TypeError) as e:
            self.respond(400, json.dumps({'error': str(e)}).encode())


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--team', choices=['amber', 'blue'], default='amber')
    p.add_argument('--db', default='cases.sqlite')
    p.add_argument('--model', help='Optional local Ollama model name')
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--action', choices=['submit', 'read', 'approve', 'reject'])
    p.add_argument('--id', default='demo')
    p.add_argument('--text', default='')
    options = p.parse_args()
    if options.action:
        print(json.dumps(execute(vars(options), options.team, options.db, options.model), indent=2))
    else:
        with HTTPServer(('127.0.0.1', options.port), Handler) as server:
            server.options = options
            print(f'Casebook · {options.team} · http://127.0.0.1:{server.server_port}', flush=True)
            server.serve_forever()
