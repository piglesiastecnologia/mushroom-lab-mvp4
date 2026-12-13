import pytest

from app import create_app
from model_service import ModelService


@pytest.fixture
def front_client(tmp_path):
    (tmp_path / "index.html").write_text("<h1>página</h1>", encoding="utf-8")
    (tmp_path / "app.js").write_text("// script", encoding="utf-8")
    return create_app(ModelService(), frontend_dir=tmp_path).test_client()


def test_root_serves_the_page(front_client):
    response = front_client.get("/")

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert "página" in response.get_data(as_text=True)


def test_page_assets_are_served_under_static(front_client):
    assert front_client.get("/static/app.js").status_code == 200


def test_static_does_not_reach_files_outside_the_frontend(front_client):
    assert front_client.get("/static/../backend/app.py").status_code == 404


def test_root_without_a_page_returns_404(tmp_path):
    client = create_app(ModelService(), frontend_dir=tmp_path).test_client()

    assert client.get("/").status_code == 404
