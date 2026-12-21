"""Shared leaf constants and concurrency gate for Evidence modules."""
import asyncio

TOKEN_PATTERN = r"[+\-\u2212]?[^\W_]+(?:[.'\u2019:/%-][^\W_]+)*%?|[$\u20ac\u00a3\u20b9]"

# ponytail: three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
_search_slots = asyncio.Semaphore(3)
