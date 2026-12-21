"""Shared leaf symbols for evidence endpoints during T6a retirement."""
# ponytail: temporary shared leaf while retired evidence modules still exist; trigger: fold into evidence_check.py and evidence_passages.py in Slice 2 once retired modules are deleted.
import asyncio

from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.claim_extraction import is_local_request

TOKEN_PATTERN = r"[+\-\u2212]?[^\W_]+(?:[.'\u2019:/%-][^\W_]+)*%?|[$\u20ac\u00a3\u20b9]"

# ponytail: three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
_search_slots = asyncio.Semaphore(3)


class SearchRoute(APIRoute):
    validation_message = "Supply saved Content ID, Claim ID, a supported provider and query strategy."
    local_message = "Evidence discovery is available only on the local development backend."
    busy_message = "Evidence discovery is busy. Try again shortly."

    @staticmethod
    def failure(*args, **kwargs):
        raise NotImplementedError("SearchRoute subclasses must define failure")

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def bounded(request):
            if not is_local_request(request):
                return self.failure("local_only", self.local_message, 403)
            if _search_slots.locked():
                return self.failure("busy", self.busy_message, 503)
            await _search_slots.acquire()
            try:
                return await handler(request)
            except RequestValidationError:
                return self.failure("invalid_request", self.validation_message, 422)
            finally:
                _search_slots.release()

        return bounded

