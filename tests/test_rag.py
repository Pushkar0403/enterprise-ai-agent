"""Tests for RAG retrieval module."""

import pytest
from app.rag import (
    simple_tokenize,
    calculate_relevance,
    retrieve_relevant_context,
    search_knowledge_base,
)


class TestTokenization:
    """Tests for tokenization functions."""

    def test_simple_tokenize_basic(self):
        """Test basic tokenization."""
        tokens = simple_tokenize("Hello World")
        assert "hello" in tokens
        assert "world" in tokens

    def test_simple_tokenize_lowercase(self):
        """Test that tokens are lowercase."""
        tokens = simple_tokenize("UPPERCASE Text")
        assert "uppercase" in tokens
        assert "text" in tokens

    def test_simple_tokenize_removes_punctuation(self):
        """Test that punctuation is removed."""
        tokens = simple_tokenize("Hello, World! How are you?")
        assert "hello" in tokens
        assert "," not in tokens
        assert "!" not in tokens

    def test_simple_tokenize_returns_set(self):
        """Test that duplicate words are deduplicated."""
        tokens = simple_tokenize("the the the word word")
        assert len(tokens) == 2
        assert "the" in tokens
        assert "word" in tokens


class TestRelevanceCalculation:
    """Tests for relevance scoring."""

    def test_calculate_relevance_full_match(self):
        """Test relevance with full overlap."""
        query = {"password", "reset"}
        doc = {"password", "reset", "help", "user"}
        score = calculate_relevance(query, doc)
        assert score == 1.0

    def test_calculate_relevance_partial_match(self):
        """Test relevance with partial overlap."""
        query = {"password", "reset", "help"}
        doc = {"password", "user", "account"}
        score = calculate_relevance(query, doc)
        assert score == pytest.approx(1 / 3)

    def test_calculate_relevance_no_match(self):
        """Test relevance with no overlap."""
        query = {"password", "reset"}
        doc = {"vacation", "leave", "balance"}
        score = calculate_relevance(query, doc)
        assert score == 0.0

    def test_calculate_relevance_empty_query(self):
        """Test relevance with empty query."""
        query = set()
        doc = {"password", "reset"}
        score = calculate_relevance(query, doc)
        assert score == 0.0

    def test_calculate_relevance_empty_doc(self):
        """Test relevance with empty document."""
        query = {"password", "reset"}
        doc = set()
        score = calculate_relevance(query, doc)
        assert score == 0.0


class TestRetrieval:
    """Tests for context retrieval."""

    def test_retrieve_password_context(self):
        """Test retrieving context for password query."""
        context = retrieve_relevant_context("password reset")
        # Should find IT policies
        assert len(context) > 0
        assert "password" in context.lower() or "reset" in context.lower()

    def test_retrieve_leave_context(self):
        """Test retrieving context for leave query."""
        context = retrieve_relevant_context("vacation leave balance")
        # Should find HR policies
        assert len(context) > 0

    def test_retrieve_software_context(self):
        """Test retrieving context for software query."""
        context = retrieve_relevant_context("install software application")
        # Should find software catalog
        assert len(context) > 0

    def test_retrieve_empty_query(self):
        """Test retrieval with empty query."""
        context = retrieve_relevant_context("")
        # Should return empty or minimal context
        assert isinstance(context, str)


class TestSearchKnowledgeBase:
    """Tests for knowledge base search function."""

    def test_search_returns_structure(self):
        """Test search returns proper structure."""
        result = search_knowledge_base("password reset")
        assert "query" in result
        assert "results" in result
        assert "total_matches" in result
        assert result["query"] == "password reset"

    def test_search_results_have_scores(self):
        """Test search results include scores."""
        result = search_knowledge_base("leave vacation")
        for item in result["results"]:
            assert "source" in item
            assert "score" in item
            assert "content" in item
            assert isinstance(item["score"], float)

    def test_search_limits_results(self):
        """Test search limits to top 3 results."""
        result = search_knowledge_base("policy")
        assert len(result["results"]) <= 3
