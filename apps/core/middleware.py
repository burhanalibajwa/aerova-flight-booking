import time


class TimingMiddleware:
    """Adds a `X-Response-Time-ms` header to every response.

    Lightweight, dependency-free way to keep an eye on server-side
    performance while developing the booking flow.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.perf_counter()
        response = self.get_response(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response["X-Response-Time-ms"] = f"{elapsed_ms:.2f}"
        return response
