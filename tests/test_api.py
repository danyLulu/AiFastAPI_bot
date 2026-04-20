from app.models import Post


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_sources_crud(client):
    create_resp = client.post(
        "/api/sources/",
        json={"type": "site", "name": "Habr", "url": "https://habr.com/rss/news", "enabled": True},
    )
    assert create_resp.status_code == 201
    source_id = create_resp.json()["id"]

    list_resp = client.get("/api/sources/")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    update_resp = client.put(f"/api/sources/{source_id}", json={"enabled": False})
    assert update_resp.status_code == 200
    assert update_resp.json()["enabled"] is False

    delete_resp = client.delete(f"/api/sources/{source_id}")
    assert delete_resp.status_code == 204


def test_keywords_crud(client):
    create_resp = client.post("/api/keywords/", json={"word": "AI"})
    assert create_resp.status_code == 201
    keyword_id = create_resp.json()["id"]
    assert create_resp.json()["word"] == "ai"

    list_resp = client.get("/api/keywords/")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    delete_resp = client.delete(f"/api/keywords/{keyword_id}")
    assert delete_resp.status_code == 204


def test_generate_manual(monkeypatch, client):
    import app.api.endpoints as endpoints

    monkeypatch.setattr(endpoints, "generate_post", lambda news: f"generated: {news.title}")

    response = client.post(
        "/api/generate/",
        json={"title": "OpenAI update", "source": "manual", "text": "New model release"},
    )
    assert response.status_code == 200
    assert "generated" in response.json()["generated_text"]

    posts_resp = client.get("/api/posts/")
    assert posts_resp.status_code == 200
    assert len(posts_resp.json()) == 1


def test_pipeline_endpoints(monkeypatch, client):
    import app.api.endpoints as endpoints

    class DummyTaskResult:
        id = "task-123"

    class DummyTask:
        @staticmethod
        def delay():
            return DummyTaskResult()

    monkeypatch.setattr(endpoints, "collect_news_task", DummyTask)
    monkeypatch.setattr(endpoints, "filter_and_generate_task", DummyTask)
    monkeypatch.setattr(endpoints, "publish_generated_posts_task", DummyTask)

    for path in ("/api/pipeline/collect", "/api/pipeline/generate", "/api/pipeline/publish"):
        resp = client.post(path)
        assert resp.status_code == 200
        assert resp.json()["task_id"] == "task-123"
