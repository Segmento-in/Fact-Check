"""Appwrite TablesDB storage for grounded Claim Records; no Pulse routing."""
import json
import re
import asyncio
from contextlib import asynccontextmanager
from uuid import UUID, uuid5

import httpx

CONTENT_TABLE = "fact_checker_content"
CLAIMS_TABLE = "fact_checker_claims"


class StorageError(Exception):
    def __init__(self, reason="storage_unavailable", status_code=503):
        self.reason = reason
        self.status_code = status_code


class ClaimStore:
    def __init__(self, config):
        endpoint = config.APPWRITE_ENDPOINT.rstrip("/")
        if not (config.APPWRITE_ENDPOINT and config.APPWRITE_PROJECT_ID and config.APPWRITE_DATABASE_ID
                and config.APPWRITE_API_KEY and config.APPWRITE_API_KEY.get_secret_value().strip()):
            raise StorageError("storage_not_configured")
        if (not re.fullmatch(r"https://(?:[a-z0-9-]+\.)?cloud\.appwrite\.io/v1", endpoint)
                or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,35}", value)
                       for value in (config.APPWRITE_PROJECT_ID, config.APPWRITE_DATABASE_ID))):
            raise StorageError("storage_not_configured")
        self.config = config
        self.base = endpoint + "/tablesdb"
        self.tables = f"/{config.APPWRITE_DATABASE_ID}/tables"

    async def request(self, client, method, path, **kwargs):
        try:
            async with client.stream(method, self.base + path, headers={
                "X-Appwrite-Project": self.config.APPWRITE_PROJECT_ID,
                "X-Appwrite-Key": self.config.APPWRITE_API_KEY.get_secret_value(),
                "Accept-Encoding": "identity",
            }, **kwargs) as response:
                if response.headers.get("content-encoding", "identity").lower() != "identity":
                    raise StorageError("storage_invalid_response", 502)
                raw = bytearray()
                if response.is_stream_consumed:
                    raw.extend(response.content)
                else:
                    async for block in response.aiter_raw():
                        raw.extend(block)
                        if len(raw) > 2_097_152:
                            break
                if len(raw) > 2_097_152:
                    raise StorageError("storage_invalid_response", 502)
                data = json.loads(raw)
                if (response.status_code == 404 and method == "GET" and "/rows/" in path
                        and isinstance(data, dict) and data.get("type") in {"row_not_found", "document_not_found"}):
                    return None
                if response.status_code == 409:
                    raise StorageError("storage_conflict", 409)
                response.raise_for_status()
                return data
        except httpx.TimeoutException:
            raise StorageError("storage_timeout", 504) from None
        except httpx.HTTPError:
            raise StorageError() from None
        except (ValueError, TypeError, RecursionError):
            raise StorageError("storage_invalid_response", 502) from None

    @asynccontextmanager
    async def connection(self):
        try:
            async with asyncio.timeout(self.config.CLAIM_STORAGE_TIMEOUT_SECONDS):
                async with httpx.AsyncClient(timeout=self.config.CLAIM_STORAGE_TIMEOUT_SECONDS,
                                             trust_env=False, follow_redirects=False) as client:
                    yield client
        except TimeoutError:
            raise StorageError("storage_timeout", 504) from None

    async def check_private_tables(self, client):
        for table in (CONTENT_TABLE, CLAIMS_TABLE):
            info = await self.request(client, "GET", f"{self.tables}/{table}")
            if not isinstance(info, dict) or info.get("$permissions") != [] or info.get("rowSecurity") is not True:
                raise StorageError("storage_not_private")

    async def save(self, content_id, text, data):
        # ponytail: append-only local/dev records, no retention/delete API; agree retention before sustained shared-project use or the first quota alert.
        # ponytail: one Free-plan transaction, 1 Content + at most 99 Claims, payload <= 1 MiB; revisit when representative extractions exceed either bound.
        if len(data["claims"]) > 99:
            raise StorageError("storage_limit", 413)
        data = {**data, "content_id": content_id, "claims": [
            {**claim, "id": uuid5(UUID(hex=content_id), str(i)).hex}
            for i, claim in enumerate(data["claims"])
        ]}
        metadata = {k: v for k, v in data.items() if k != "claims"}
        # ponytail: Claim Records remain JSON, indexed only by Content; add typed columns when an approved query needs fields inside a Claim Record.
        content = {"text": text, "result_json": json.dumps(metadata, ensure_ascii=False),
                   "claim_count": len(data["claims"]), "model_name": self.config.GROQ_CLAIM_MODEL,
                   "schema_version": data["schema_version"], "$permissions": []}
        operations = [{"action": "create", "databaseId": self.config.APPWRITE_DATABASE_ID,
                       "tableId": CONTENT_TABLE, "rowId": content_id, "data": content}]
        operations += [{"action": "create", "databaseId": self.config.APPWRITE_DATABASE_ID,
                        "tableId": CLAIMS_TABLE, "rowId": claim["id"], "data": {
                            "content_id": content_id, "position": i,
                            "$permissions": [],
                            "record_json": json.dumps(claim, ensure_ascii=False),
                        }} for i, claim in enumerate(data["claims"])]
        if len(json.dumps({"operations": operations}, ensure_ascii=False).encode("utf-8")) > 1_048_576:
            raise StorageError("storage_limit", 413)
        async with self.connection() as client:
            await self.check_private_tables(client)
            # ponytail: uncommitted staging relies on Appwrite's 60-second expiry; add explicit cleanup if pending transactions approach shared quota or require faster release.
            transaction = await self.request(client, "POST", "/transactions", json={"ttl": 60})
            if (not isinstance(transaction, dict) or not isinstance(transaction.get("$id"), str)
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,35}", transaction["$id"])
                    or transaction.get("status") != "pending"):
                raise StorageError("storage_invalid_response", 502)
            tx = transaction["$id"]
            await self.request(client, "POST", f"/transactions/{tx}/operations", json={"operations": operations})
            committed = await self.request(client, "PATCH", f"/transactions/{tx}", json={"commit": True})
            if not isinstance(committed, dict) or committed.get("$id") != tx:
                raise StorageError("storage_invalid_response", 502)
            if committed.get("status") != "committed":
                raise StorageError("storage_unconfirmed")
        return data

    async def read(self, content_id):
        async with self.connection() as client:
            await self.check_private_tables(client)
            row = await self.request(client, "GET", f"{self.tables}/{CONTENT_TABLE}/rows/{content_id}")
            if row is None:
                return None
            query = {"method": "equal", "attribute": "content_id", "values": [content_id]}
            result = await self.request(client, "GET", f"{self.tables}/{CLAIMS_TABLE}/rows", params=[
                ("queries[]", json.dumps(query)), ("queries[]", json.dumps({"method": "limit", "values": [100]})),
            ])
        try:
            if (type(row["claim_count"]) is not int or not 0 <= row["claim_count"] <= 99
                    or row["$id"] != content_id or row["$permissions"] != []
                    or row["schema_version"] not in (1, 2, 3) or type(row["schema_version"]) is not int
                    or len(result["rows"]) != row["claim_count"] or result["total"] != row["claim_count"]):
                raise ValueError()
            records = []
            for i, claim in enumerate(sorted(result["rows"], key=lambda r: r["position"])):
                record = json.loads(claim["record_json"])
                if (claim["content_id"] != content_id or type(claim["position"]) is not int
                        or claim["position"] != i or claim["$permissions"] != []
                        or claim["$id"] != record["id"] or record["id"] != uuid5(UUID(hex=content_id), str(i)).hex):
                    raise ValueError()
                records.append(record)
            data = {**json.loads(row["result_json"]), "text": row["text"], "claims": records,
                    "model_name": row["model_name"], "schema_version": row["schema_version"]}
            if data["content_id"] != content_id:
                raise ValueError()
            return data
        except (ValueError, TypeError, KeyError, RecursionError):
            raise StorageError("storage_invalid_response", 502) from None
