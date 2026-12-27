import pytest
from requests import Session

from poridhiframe.api import API
from poridhiframe.middleware import Middleware

def test_basic_route_adding(api: API):
    @api.route("/home")
    def home(request, response):
        response.text = "Hello, World!"

def test_route_overlap_throws_exception(api: API):
    @api.route("/home")
    def home(request, response):
        response.text = "Hello, World!"

    with pytest.raises(AssertionError):
        @api.route("/home")
        def home_2(request, response):
            response.text = "Hello, World!"

def test_client_can_send_requests(api: API, client: Session):
    response_text = "Hello from test client"

    @api.route("/test")
    def test(request, response):
        response.text = response_text

    assert client.get("http://testserver/test").text == response_text

def test_parameterized_route(api: API, client: Session):
    @api.route("/hello/{name}")
    def hello(req, resp, name):
        resp.text = f"Hello {name}"

    assert client.get("http://testserver/hello/Alice").text == "Hello Alice"
    assert client.get("http://testserver/hello/Bob").text == "Hello Bob"

def test_default_404_response(client: Session):
    response = client.get("http://testserver/hello")

    assert response.status_code == 404
    assert response.text == "Not Found"

def test_class_based_handler_get(api: API, client: Session):
    response_text = "This is a GET request"

    @api.route("/books")
    class BookResource:
        def get(self, req, resp):
            resp.text = response_text

    assert client.get("http://testserver/books").text == response_text

def test_class_based_handler_not_allowed_method(api: API, client: Session):
    @api.route("/books")
    class BookResource:
        def post(self, req, resp):
            resp.text = "Only POST allowed"

    with pytest.raises(AttributeError):
        client.get("http://testserver/books")

def test_alternative_route(api: API, client: Session):
    response_text = "Alternative way to add a route"

    def home(req, resp):
        resp.text = response_text

    api.add_route("/alternative", home)

    assert client.get("http://testserver/alternative").text == response_text

def test_template(api: API, client: Session):
    @api.route("/html")
    def page_handler(req, resp):
        resp.body = api.template("index.html", context={
            "title": "Some Title",
            "name": "Some Name"
        }).encode()

    response = client.get("http://testserver/html")

    assert 'text/html' in response.headers['Content-type']
    assert 'Some Title' in response.text
    assert 'Some Name' in response.text

def test_custom_exception_handler(api: API, client: Session):
    ERROR = "AttributeErrorHappened"

    def on_exception(req, resp, exc):
        resp.text = ERROR

    api.add_exception_handler(on_exception)

    @api.route("/")
    def index(req, resp):
        raise AttributeError()

    assert client.get("http://testserver/").text == ERROR

def test_404_is_returned_for_nonexistent_static_file(tmpdir_factory: pytest.TempdirFactory):
    dummy_dir = tmpdir_factory.mktemp("dummy")
    api = API(static_dir=str(dummy_dir))
    client = api.test_session()

    assert client.get("http://testserver/css/main.css").status_code == 404

def test_assets_are_served(tmpdir_factory: pytest.TempdirFactory):
    FILE_DIR = "css"
    FILE_NAME = "main.css"
    FILE_CONTENTS = "body { background: red }"

    public_dir = tmpdir_factory.mktemp("public")
    public_dir.mkdir(FILE_DIR).join(FILE_NAME).write(FILE_CONTENTS)
    api = API(static_dir=str(public_dir))
    client = api.test_session()

    response = client.get(f"http://testserver/{FILE_DIR}/{FILE_NAME}")

    assert response.status_code == 200
    assert response.text == FILE_CONTENTS

def test_middleware_methods_are_called(api: API, client: Session):
    process_request_called = False
    process_response_called = False

    class CallMiddlewareMethods(Middleware):
        def process_request(self, request):
            nonlocal process_request_called
            process_request_called = True

        def process_response(self, request, response):
            nonlocal process_response_called
            process_response_called = True

    api.add_middleware(CallMiddlewareMethods)

    @api.route("/")
    def index(req, resp):
        resp.text = "YOLO"

    response = client.get("http://testserver/")

    assert response.text == 'YOLO'
    assert process_request_called == True
    assert process_response_called == True

def test_allowed_methods_for_function_based_handlers(api: API, client: Session):
    @api.route("/home", allowed_methods=["POST"])
    def home(req, resp):
        resp.text = "Hello"

    with pytest.raises(AttributeError):
        client.get("http://testserver/home")

    assert client.post("http://testserver/home").text == "Hello"

def test_default_allowed_methods(api: API, client: Session):
    def default_handler(req, resp):
        resp.text = req.method

    api.add_route("/default", default_handler)

    assert client.get("http://testserver/default").text == "GET"
    assert client.post("http://testserver/default").text == "POST"
    assert client.put("http://testserver/default").text == "PUT"

def test_class_based_handlers_still_work(api: API, client: Session):
    @api.route("/resource")
    class TestResource:
        def get(self, req, resp):
            resp.text = "GET"

        def post(self, req, resp):
            resp.text = "POST"

    assert client.get("http://testserver/resource").text == "GET"
    assert client.post("http://testserver/resource").text == "POST"

    # PUT not implemented - should raise AttributeError
    with pytest.raises(AttributeError):
        client.put("http://testserver/resource")

def test_json_response_helper(api: API, client: Session):
    @api.route("/json")
    def json_handler(req, resp):
        resp.json = {"name": "PoridhiFrame"}

    response = client.get("http://testserver/json")
    json_body = response.json()

    assert "application/json" in response.headers["Content-Type"]
    assert json_body["name"] == "PoridhiFrame"

def test_html_response_helper(api: API, client: Session):
    @api.route("/html")
    def json_handler(req, resp):
        resp.html = api.template("index.html", context={"title": "Best Title", "name": "Best Name"})

    response = client.get("http://testserver/html")

    assert "text/html" in response.headers["Content-Type"]
    assert "Best Title" in response.text
    assert "Best Name" in response.text

def test_text_response_helper(api: API, client: Session):
    @api.route("/text")
    def json_handler(req, resp):
        resp.text = "Hello, World!"

    response = client.get("http://testserver/text")

    assert "text/plain" in response.headers["Content-Type"]
    assert response.text == "Hello, World!"

def test_manually_setting_body(api: API, client: Session):
    @api.route("/body")
    def json_handler(req, resp):
        resp.body = b"Hello, World!"
        resp.content_type = "text/plain"

    response = client.get("http://testserver/body")

    assert "text/plain" in response.headers["Content-Type"]
    assert response.text == "Hello, World!"

def test_response_property_priority(api: API, client: Session):
    @api.route("/priority")
    def json_handler(req, resp):
        resp.json = {"type": "json"}
        resp.html = "<h1>HTML</h1>"
        resp.text = "Plain Text"

    response = client.get("http://testserver/priority")

    assert "text/plain" in response.headers["Content-Type"]
    assert response.text == "Plain Text"

def test_empty_response_handling(api: API, client: Session):
    @api.route("/empty")
    def empty_handler(req, resp):
        pass

    response = client.get("http://testserver/empty")

    assert "text/html" in response.headers["Content-Type"]
    assert response.status_code == 200
    assert response.text == ""
