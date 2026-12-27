from poridhiframe.api import API
from poridhiframe.middleware import SimpleCustomMiddleware, RequestTimingMiddleware

app = API()

@app.route("/home")
def home(request, response):
    # response.text = "Hello from the HOME page"
    # response.content_type = "text/plain"
    response.json = {"title": "Hello"}
    response.content_type = "application/json"

def about(request, response, name):
    response.text = f"Hello, {name}"

@app.route("/template")
def template_handler(req, resp):
    resp.html = app.template("index.html", context={"name": "PoridhiFrame", "title": "Best Framework"})

@app.route("/json")
def json_handler(req, resp):
    resp.json = {"name": "data", "type": "JSON"}

@app.route("/users")
def users_api(res, resp):
    users = [
        {"id": 1, "name": "Alice", "email": "alice@example.com"},
        {"id": 2, "name": "Bob", "email": "bob@example.com"}
    ]
    resp.json = {"users": users, "total": len(users)}

@app.route("/text")
def text_handler(req, resp):
    resp.text = "This is a simple text"

@app.route("/exception")
def exception_throwing_handler(req, resp):
    raise AssertionError("This handler should not be used.")

@app.route("/books")
class BooksResource:
    def get(self, req, resp):
        resp.json = {"books": ["Book 1", "Book 2", "Book 3"]}

    def post(self, req, resp):
        resp.json = {"message": "Book created successfully"}

def custom_exception_handler(req, resp, exception):
    resp.text = f"Error occurred: {str(exception)}"

app.add_route("/hello/{name}", about)
app.add_exception_handler(custom_exception_handler)

app.add_middleware(SimpleCustomMiddleware)
app.add_middleware(RequestTimingMiddleware)
