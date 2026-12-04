import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from src.calculator import add


def get_response(target):
    url = urlsplit(target)
    if url.path == '/health':
        return 200, {'status': 'ok'}
    if url.path != '/add':
        return 404, {'error': 'not found'}

    query = parse_qs(url.query, keep_blank_values=True)
    try:
        a, = query['a']
        b, = query['b']
        result = add(int(a), int(b))
    except (KeyError, ValueError):
        return 400, {'error': 'a and b must each be supplied as an integer'}
    return 200, {'result': result}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, payload = get_response(self.path)
        body = json.dumps(payload, separators=(',', ':')).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    with ThreadingHTTPServer(('0.0.0.0', 8080), Handler) as server:
        server.serve_forever()
