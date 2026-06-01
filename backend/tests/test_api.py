"""
API endpoint tests for the RAG chatbot.

Covers POST /api/query and GET /api/courses: request parsing, response shape,
session management, course-info population, and error propagation.
"""

import pytest
from test_data import SAMPLE_ANSWER, SAMPLE_SOURCES, SAMPLE_COURSE_INFO, SAMPLE_ANALYTICS


class TestQueryEndpoint:
    """Tests for POST /api/query"""

    def test_valid_query_returns_200(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        assert response.status_code == 200

    def test_response_has_required_fields(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert "session_id" in data

    def test_answer_text_matches_mock(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        assert response.json()["answer"] == SAMPLE_ANSWER

    # ── Session handling ──────────────────────────────────────────────────────

    def test_creates_session_when_none_provided(self, client, mock_rag_system):
        response = client.post("/api/query", json={"query": "What is Python?"})
        mock_rag_system.session_manager.create_session.assert_called_once()
        assert response.json()["session_id"] == "session_test_1"

    def test_uses_provided_session_id(self, client, mock_rag_system):
        response = client.post(
            "/api/query",
            json={"query": "What is Python?", "session_id": "existing_session"},
        )
        mock_rag_system.session_manager.create_session.assert_not_called()
        assert response.json()["session_id"] == "existing_session"

    def test_passes_query_and_session_to_rag(self, client, mock_rag_system):
        client.post("/api/query", json={"query": "What is Python?"})
        mock_rag_system.query.assert_called_once_with("What is Python?", "session_test_1")

    # ── Sources ───────────────────────────────────────────────────────────────

    def test_sources_list_is_returned(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        sources = response.json()["sources"]
        assert isinstance(sources, list)
        assert len(sources) == len(SAMPLE_SOURCES)

    def test_source_contains_label_and_url(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        source = response.json()["sources"][0]
        assert source["label"] == SAMPLE_SOURCES[0]["label"]
        assert source["url"] == SAMPLE_SOURCES[0]["url"]

    # ── Course info ───────────────────────────────────────────────────────────

    def test_course_info_is_none_when_rag_returns_empty(self, client):
        response = client.post("/api/query", json={"query": "What is Python?"})
        assert response.json()["course_info"] is None

    def test_course_info_populated_when_rag_returns_data(self, client, mock_rag_system):
        mock_rag_system.query.return_value = ("Answer", [], SAMPLE_COURSE_INFO)
        response = client.post("/api/query", json={"query": "Tell me about Python Basics"})
        data = response.json()
        assert data["course_info"] is not None
        assert len(data["course_info"]) == 1

    def test_course_info_fields_are_mapped_correctly(self, client, mock_rag_system):
        mock_rag_system.query.return_value = ("Answer", [], SAMPLE_COURSE_INFO)
        response = client.post("/api/query", json={"query": "Tell me about Python Basics"})
        course = response.json()["course_info"][0]
        assert course["title"] == "Python Basics"
        assert course["course_link"] == "https://example.com/python-basics"
        assert len(course["lessons"]) == 1
        lesson = course["lessons"][0]
        assert lesson["lesson_number"] == 1
        assert lesson["lesson_title"] == "Introduction to Python"
        assert lesson["lesson_link"] == "https://example.com/python-basics/lesson1"

    # ── Error handling ────────────────────────────────────────────────────────

    def test_returns_500_when_rag_raises(self, client, mock_rag_system):
        mock_rag_system.query.side_effect = RuntimeError("Database connection failed")
        response = client.post("/api/query", json={"query": "What is Python?"})
        assert response.status_code == 500
        assert "Database connection failed" in response.json()["detail"]

    def test_returns_422_when_query_field_missing(self, client):
        response = client.post("/api/query", json={"session_id": "abc"})
        assert response.status_code == 422

    def test_returns_422_when_query_is_null(self, client):
        response = client.post("/api/query", json={"query": None})
        assert response.status_code == 422


class TestCoursesEndpoint:
    """Tests for GET /api/courses"""

    def test_returns_200(self, client):
        response = client.get("/api/courses")
        assert response.status_code == 200

    def test_response_has_required_fields(self, client):
        data = client.get("/api/courses").json()
        assert "total_courses" in data
        assert "course_titles" in data

    def test_returns_correct_course_count(self, client):
        data = client.get("/api/courses").json()
        assert data["total_courses"] == SAMPLE_ANALYTICS["total_courses"]

    def test_returns_correct_course_titles(self, client):
        data = client.get("/api/courses").json()
        assert data["course_titles"] == SAMPLE_ANALYTICS["course_titles"]

    def test_empty_catalog_returns_zero_count(self, client, mock_rag_system):
        mock_rag_system.get_course_analytics.return_value = {
            "total_courses": 0,
            "course_titles": [],
        }
        data = client.get("/api/courses").json()
        assert data["total_courses"] == 0
        assert data["course_titles"] == []

    def test_calls_get_course_analytics_once(self, client, mock_rag_system):
        client.get("/api/courses")
        mock_rag_system.get_course_analytics.assert_called_once()

    def test_returns_500_when_analytics_raises(self, client, mock_rag_system):
        mock_rag_system.get_course_analytics.side_effect = RuntimeError("Storage unavailable")
        response = client.get("/api/courses")
        assert response.status_code == 500
        assert "Storage unavailable" in response.json()["detail"]
