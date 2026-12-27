import time
from wsgiref.types import WSGIEnvironment
from webob import Request, Response

from .response import Response as CustomResponse

class Middleware:
    def __init__(self, next):
        self.next = next

    def __call__(self, environ: WSGIEnvironment, start_response):
        request = Request(environ)
        response: CustomResponse = self.handle_request(request)
        return response(environ, start_response)

    def add(self, middleware_cls):
        self.next = middleware_cls(self.next)

    def process_request(self, request: Request):
        pass

    def process_response(self, request: Request, response: Response):
        pass

    def handle_request(self, request: Request):
        self.process_request(request)
        response = self.next.handle_request(request)
        self.process_response(request, response)

        return response

class SimpleCustomMiddleware(Middleware):
    def process_request(self, req):
        pass

    def process_response(self, req, resp):
        pass

class RequestTimingMiddleware(Middleware):
    def process_request(self, req):
        import time
        req.start_time = time.time()

    def process_response(self, req, resp):
        if hasattr(req, 'start_time'):
            duration = time.time() - req.start_time
            resp.headers['X-Response-Time'] = f"{duration:.4f}s"
