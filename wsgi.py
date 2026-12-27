from wsgiref.simple_server import make_server

class API:
    def __init__(self):
        pass

    def __call__(self, environ: dict, start_response, *args, **kwds):
        response = [f"{key}: {value}" for key, value in environ.items()]
        response_headers = [('Content-type', 'text/plain')]
        start_response('200 OK', response_headers)
        return ["\n".join(response).encode("utf-8")]

server = make_server(host="localhost", port=8000, app=API)
server.serve_forever()
