# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import httpx
import json
from collections.abc import AsyncIterator

class ApiClient:
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def _post(self, path: str, payload: dict, timeout: float | None = None, headers: dict | None = None) -> httpx.Response:
        t = self.timeout if timeout is None else timeout
        async with httpx.AsyncClient(timeout=t) as client:
            return await client.post(f"{self.base_url}{path}",json=payload,headers=headers)

    async def _put(self, path: str, payload: dict, timeout: float | None = None) -> httpx.Response:
        t = self.timeout if timeout is None else timeout
        async with httpx.AsyncClient(timeout=t) as client:
            return await client.put(f"{self.base_url}{path}", json=payload)

    async def login(self, username: str, password: str) -> httpx.Response:
        return await self._post("/login", {"username": username, "password": password})

    async def logout(self, token: str) -> httpx.Response:
        return await self._post("/logout", {}, headers={"Authorization": f"Bearer {token}"})

    async def aisql(self, token: str, question: str) -> httpx.Response:
        return await self._post("/aisql", {"question": question}, headers={"Authorization": f"Bearer {token}"})

    async def add_user(self, payload: dict) -> httpx.Response:
        return await self._post("/add_user", payload)

    async def delete_user(self, payload: dict) -> httpx.Response:
        return await self._post("/delete_user", payload)

    async def database(self, payload: dict) -> httpx.Response:
        return await self._post("/database", payload)

    async def delete_part(self, payload: dict) -> httpx.Response:
        return await self._post("/delete_part", payload)

    async def update_part(self, payload: dict) -> httpx.Response:
        return await self._put("/update_part", payload)

    async def update_user(self, payload: dict) -> httpx.Response:
        return await self._put("/update_user", payload)

    async def _stream(self, path: str, payload: dict, token: str) -> AsyncIterator[dict]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                    "POST",
                    f"{self.base_url}{path}",
                    headers={"Authorization": f"Bearer {token}"},
                    json=payload
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line:
                        yield json.loads(line)

    def aisql_stream(self, token: str, question: str) -> AsyncIterator[dict]:
        return self._stream("/aisql/stream", {"question": question}, token)