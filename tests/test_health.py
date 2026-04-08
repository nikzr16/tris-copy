"""Integration tests for health endpoint behavior."""


async def test_health_check_returns_ok(client) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "app": "tris"}
