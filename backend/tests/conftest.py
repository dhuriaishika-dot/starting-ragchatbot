"""
Shared fixtures for RAG chatbot API tests.

Builds a minimal test FastAPI app that mirrors app.py's endpoints without
mounting static files, avoiding the directory-not-found issue at import time.
"""

import sys
import os

# Add backend/ and backend/tests/ to sys.path before any local imports.
# pytest.ini_options pythonpath adds backend/ when running via pytest, but
# conftest.py is processed before that takes effect, so we handle it explicitly.
_tests_dir = os.path.dirname(__file__)
_backend_dir = os.path.join(_tests_dir, "..")
sys.path.insert(0, _backend_dir)
sys.path.insert(0, _tests_dir)

import pytest
from unittest.mock import MagicMock
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from typing import List, Optional

from test_data import SAMPLE_ANSWER, SAMPLE_SOURCES, SAMPLE_ANALYTICS


# ── Pydantic models (mirrors app.py) ─────────────────────────────────────────
# Defined here so the test app and test assertions share one source of truth.

class QueryRequest(BaseModel):
    query: str
    session_id: Optional[str] = None


class SourceItem(BaseModel):
    label: str
    url: Optional[str] = None


class LessonItem(BaseModel):
    lesson_number: int
    lesson_title: str
    lesson_link: Optional[str] = None


class CourseInfoItem(BaseModel):
    title: str
    course_link: Optional[str] = None
    lessons: List[LessonItem] = []


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceItem]
    session_id: str
    course_info: Optional[List[CourseInfoItem]] = None


class CourseStats(BaseModel):
    total_courses: int
    course_titles: List[str]


# ── Test app factory ──────────────────────────────────────────────────────────

def build_test_app(rag_system) -> FastAPI:
    """
    Return a FastAPI app with the same route logic as app.py but no static
    file mount, injecting rag_system so tests can configure it freely.
    """
    test_app = FastAPI(title="Test RAG API")

    @test_app.post("/api/query", response_model=QueryResponse)
    async def query_documents(request: QueryRequest):
        try:
            session_id = request.session_id
            if not session_id:
                session_id = rag_system.session_manager.create_session()

            answer, sources, raw_course_info = rag_system.query(request.query, session_id)

            course_info_items = (
                [
                    CourseInfoItem(
                        title=ci["title"],
                        course_link=ci.get("course_link"),
                        lessons=[
                            LessonItem(
                                lesson_number=l["lesson_number"],
                                lesson_title=l["lesson_title"],
                                lesson_link=l.get("lesson_link"),
                            )
                            for l in ci.get("lessons", [])
                        ],
                    )
                    for ci in raw_course_info
                ]
                if raw_course_info
                else None
            )

            return QueryResponse(
                answer=answer,
                sources=sources,
                session_id=session_id,
                course_info=course_info_items,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @test_app.get("/api/courses", response_model=CourseStats)
    async def get_course_stats():
        try:
            analytics = rag_system.get_course_analytics()
            return CourseStats(
                total_courses=analytics["total_courses"],
                course_titles=analytics["course_titles"],
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    return test_app


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_rag_system():
    """Pre-configured MagicMock standing in for RAGSystem."""
    rag = MagicMock()
    rag.session_manager.create_session.return_value = "session_test_1"
    rag.query.return_value = (SAMPLE_ANSWER, SAMPLE_SOURCES, [])
    rag.get_course_analytics.return_value = SAMPLE_ANALYTICS
    return rag


@pytest.fixture
def client(mock_rag_system):
    """TestClient wrapping the test app with a fresh mock for every test."""
    app = build_test_app(mock_rag_system)
    return TestClient(app)
