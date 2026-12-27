import os
import inspect
from parse import parse
from wsgiref.types import WSGIEnvironment
from webob import Request
from requests import session as RequestsSession
from wsgiadapter import WSGIAdapter as RequestsWSGIAdapter
from jinja2 import Environment, FileSystemLoader
from whitenoise import WhiteNoise

from .middleware import Middleware
from .response import Response

class API:
    def __init__(self, templates_dir="templates", static_dir="static"):
        self.routes = {}
        self.templates_env = Environment(loader=FileSystemLoader(os.path.abspath(templates_dir)))
        self.exception_handler = None
        self.static_dir = static_dir
        self.middleware = Middleware(self)
        self.whitenoise = WhiteNoise(self.middleware, root=static_dir)

    def __call__(self, environ: WSGIEnvironment, start_response):
        return self.whitenoise(environ, start_response)

    def add_middleware(self, middleware_cls):
        self.middleware.add(middleware_cls)

    def add_route(self, path, handler, allowed_methods=None):
        # if path in self.routes:
        #     raise AssertionError("Such route already exists.")
        assert path not in self.routes, "Such route already exists."

        if not allowed_methods:
            allowed_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]

        self.routes[path] = {
            "handler": handler,
            "allowed_methods": [method.lower() for method in allowed_methods]
        }

    def route(self, path: str, allowed_methods=None):
        def wrapper(handler):
            self.add_route(path, handler, allowed_methods)
            return handler
        return wrapper

    def default_response(self, response: Response):
        response.status_code = 404
        response.text = "Not Found"

    def find_handler(self, request_path):
        for path, handler_data in self.routes.items():
            parse_result = parse(path, request_path)
            if parse_result:
                return handler_data, parse_result.named # {'id': 1, 'name': 'aa'}
        return None, None

    def handle_request(self, request: Request):
        response = Response()
        handler_data, kwargs = self.find_handler(request.path)

        try:
            if handler_data:
                handler = handler_data["handler"]
                allowed_methods = handler_data["allowed_methods"]

                if inspect.isclass(handler):
                    handler = getattr(handler(), request.method.lower(), None)
                    if not handler:
                        raise AttributeError("Method not allowed", request.method)
                else:
                    if request.method.lower() not in allowed_methods:
                        raise AttributeError("Method not allowed", request.method)

                handler(request, response, **kwargs)
            else:
                self.default_response(response)
        except Exception as e:
            if not self.exception_handler:
                raise e
            self.exception_handler(request, response, e)

        return response

    def test_session(self, base_url="http://testserver"):
        session = RequestsSession()
        session.mount(prefix=base_url, adapter=RequestsWSGIAdapter(self))
        return session

    def template(self, template_name, context=None):
        if not context:
            context = {}
        return self.templates_env.get_template(template_name).render(**context)

    def add_exception_handler(self, exception_handler):
        self.exception_handler = exception_handler
