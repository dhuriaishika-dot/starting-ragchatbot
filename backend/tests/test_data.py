"""Shared test data used by conftest.py fixtures and test assertions."""

SAMPLE_ANSWER = (
    "Python is a high-level programming language widely used in data science."
)

SAMPLE_SOURCES = [
    {"label": "Python Basics - Lesson 1", "url": "https://example.com/python/lesson1"},
]

SAMPLE_COURSE_INFO = [
    {
        "title": "Python Basics",
        "course_link": "https://example.com/python-basics",
        "lessons": [
            {
                "lesson_number": 1,
                "lesson_title": "Introduction to Python",
                "lesson_link": "https://example.com/python-basics/lesson1",
            }
        ],
    }
]

SAMPLE_ANALYTICS = {
    "total_courses": 2,
    "course_titles": ["Python Basics", "Data Science 101"],
}
