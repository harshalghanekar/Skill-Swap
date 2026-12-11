from pymongo.errors import PyMongoError
from django.shortcuts import render

class MongoErrorMiddleware:
    """Turn database failures into an understandable service response."""
    def __init__(self, get_response): self.get_response=get_response
    def __call__(self, request):
        try: return self.get_response(request)
        except PyMongoError: return render(request,"database_error.html",status=503)
    def process_exception(self, request, exception):
        if isinstance(exception, PyMongoError): return render(request,"database_error.html",status=503)
        return None
