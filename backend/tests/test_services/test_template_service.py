"""
Unit tests for Template Service.

Tests variable extraction, injection, and validation.
"""

import pytest
from app.services.template_service import TemplateService


@pytest.fixture
def template_svc():
    """Create a TemplateService instance for testing."""
    return TemplateService()


class TestExtractVariables:
    """Tests for extract_variables method."""

    def test_basic_extraction(self, template_svc):
        """Test basic variable extraction."""
        content = "Hello {{name}}"
        variables = template_svc.extract_variables(content)
        assert variables == ["name"]

    def test_multiple_variables(self, template_svc):
        """Test extraction of multiple variables."""
        content = "{{var1}} and {{var2}}"
        variables = template_svc.extract_variables(content)
        assert variables == ["var1", "var2"]

    def test_duplicates_removed(self, template_svc):
        """Test that duplicate variables are removed."""
        content = "{{x}} {{x}}"
        variables = template_svc.extract_variables(content)
        assert variables == ["x"]

    def test_sorted_output(self, template_svc):
        """Test that variables are sorted alphabetically."""
        content = "{{z}} {{a}} {{m}}"
        variables = template_svc.extract_variables(content)
        assert variables == ["a", "m", "z"]

    def test_with_underscores_and_hyphens(self, template_svc):
        """Test variables with underscores and hyphens."""
        content = "{{var_name}} {{var-name-2}}"
        variables = template_svc.extract_variables(content)
        assert variables == ["var-name-2", "var_name"]

    def test_with_whitespace(self, template_svc):
        """Test variables with whitespace inside braces."""
        content = "{{ var }}"
        variables = template_svc.extract_variables(content)
        assert variables == ["var"]

    def test_invalid_syntax_ignored(self, template_svc):
        """Test that invalid syntax patterns are ignored."""
        content = "{var} {{var}} {{{var}}} var"
        variables = template_svc.extract_variables(content)
        # Only {{var}} is valid
        assert variables == ["var"]

    def test_empty_string(self, template_svc):
        """Test extraction from empty string."""
        variables = template_svc.extract_variables("")
        assert variables == []

    def test_no_variables(self, template_svc):
        """Test content with no variables."""
        content = "This is just plain text"
        variables = template_svc.extract_variables(content)
        assert variables == []

    def test_complex_prompt(self, template_svc):
        """Test extraction from complex prompt."""
        content = """
        You are a {{role}}.
        Your task is to {{task}}.
        Use a {{tone}} tone.
        The topic is {{topic}}.
        """
        variables = template_svc.extract_variables(content)
        assert variables == ["role", "task", "tone", "topic"]

    def test_very_long_string(self, template_svc):
        """Test extraction from very long string."""
        content = "x" * 10000 + "{{var}}" + "y" * 10000
        variables = template_svc.extract_variables(content)
        assert variables == ["var"]


class TestInjectVariables:
    """Tests for inject_variables method."""

    def test_basic_injection(self, template_svc):
        """Test basic variable injection."""
        content = "Hello {{name}}"
        variables = {"name": "Alice"}
        result = template_svc.inject_variables(content, variables)
        assert result == "Hello Alice"

    def test_multiple_variables(self, template_svc):
        """Test injection of multiple variables."""
        content = "Hello {{name}}, you are {{age}} years old"
        variables = {"name": "Alice", "age": "25"}
        result = template_svc.inject_variables(content, variables)
        assert result == "Hello Alice, you are 25 years old"

    def test_multiple_occurrences(self, template_svc):
        """Test injection when same variable appears multiple times."""
        content = "{{x}} and {{x}}"
        variables = {"x": "hi"}
        result = template_svc.inject_variables(content, variables)
        assert result == "hi and hi"

    def test_with_whitespace(self, template_svc):
        """Test injection with whitespace inside braces."""
        content = "Hello {{ name }}"
        variables = {"name": "Bob"}
        result = template_svc.inject_variables(content, variables)
        assert result == "Hello Bob"

    def test_special_characters_in_value(self, template_svc):
        """Test injection with special characters in values."""
        content = "Message: {{msg}}"
        variables = {"msg": "It's a \"test\"!\nNew line."}
        result = template_svc.inject_variables(content, variables)
        assert result == "Message: It's a \"test\"!\nNew line."

    def test_unicode_in_value(self, template_svc):
        """Test injection with Unicode characters."""
        content = "{{greeting}} {{name}}"
        variables = {"greeting": "你好", "name": "Alice"}
        result = template_svc.inject_variables(content, variables)
        assert result == "你好 Alice"

    def test_extra_variables_ignored(self, template_svc):
        """Test that extra variables not in template are ignored."""
        content = "Hello {{name}}"
        variables = {"name": "Alice", "age": "25", "city": "NYC"}
        result = template_svc.inject_variables(content, variables)
        assert result == "Hello Alice"

    def test_empty_content(self, template_svc):
        """Test injection with empty content."""
        result = template_svc.inject_variables("", {"name": "Alice"})
        assert result == ""

    def test_no_variables_in_content(self, template_svc):
        """Test injection when content has no variables."""
        content = "Plain text"
        result = template_svc.inject_variables(content, {"name": "Alice"})
        assert result == "Plain text"

    def test_integer_value(self, template_svc):
        """Test injection with integer value."""
        content = "Count: {{count}}"
        variables = {"count": 42}
        result = template_svc.inject_variables(content, variables)
        assert result == "Count: 42"


class TestValidateVariables:
    """Tests for validate_variables method."""

    def test_valid_single_variable(self, template_svc):
        """Test validation with single valid variable."""
        content = "Hello {{name}}"
        variables = {"name": "Alice"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is True
        assert missing == []

    def test_valid_multiple_variables(self, template_svc):
        """Test validation with multiple valid variables."""
        content = "Hello {{name}}, you are {{age}}"
        variables = {"name": "Alice", "age": "25"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is True
        assert missing == []

    def test_missing_one_variable(self, template_svc):
        """Test validation with one missing variable."""
        content = "Hello {{name}}, you are {{age}}"
        variables = {"name": "Alice"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert missing == ["age"]

    def test_missing_multiple_variables(self, template_svc):
        """Test validation with multiple missing variables."""
        content = "{{x}} {{y}} {{z}}"
        variables = {"x": "1"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert set(missing) == {"y", "z"}

    def test_empty_value(self, template_svc):
        """Test validation with empty string value."""
        content = "Hello {{name}}"
        variables = {"name": ""}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert missing == ["name"]

    def test_whitespace_only_value(self, template_svc):
        """Test validation with whitespace-only value."""
        content = "Hello {{name}}"
        variables = {"name": "   "}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert missing == ["name"]

    def test_none_value(self, template_svc):
        """Test validation with None value."""
        content = "Hello {{name}}"
        variables = {"name": None}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert missing == ["name"]

    def test_extra_variables_ignored(self, template_svc):
        """Test validation ignores extra variables not in template."""
        content = "Hello {{name}}"
        variables = {"name": "Alice", "age": "25", "city": "NYC"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is True
        assert missing == []

    def test_no_variables_in_content(self, template_svc):
        """Test validation with no variables in content."""
        content = "Plain text"
        variables = {}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is True
        assert missing == []

    def test_empty_content(self, template_svc):
        """Test validation with empty content."""
        is_valid, missing = template_svc.validate_variables("", {"name": "Alice"})
        assert is_valid is True
        assert missing == []

    def test_all_missing(self, template_svc):
        """Test validation when all variables are missing."""
        content = "{{x}} {{y}} {{z}}"
        variables = {}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert set(missing) == {"x", "y", "z"}

    def test_missing_sorted(self, template_svc):
        """Test that missing variables are returned sorted."""
        content = "{{z}} {{a}} {{m}}"
        variables = {}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert missing == ["a", "m", "z"]


class TestIntegration:
    """Integration tests combining extraction, validation, and injection."""

    def test_full_workflow(self, template_svc):
        """Test complete workflow: extract, validate, inject."""
        content = "Hello {{name}}, you are {{age}} years old. Welcome to {{city}}!"

        # Step 1: Extract variables
        variables_list = template_svc.extract_variables(content)
        assert set(variables_list) == {"age", "city", "name"}

        # Step 2: Validate with values
        variables = {"name": "Alice", "age": "25", "city": "NYC"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is True

        # Step 3: Inject variables
        result = template_svc.inject_variables(content, variables)
        assert result == "Hello Alice, you are 25 years old. Welcome to NYC!"

    def test_workflow_with_missing_variable(self, template_svc):
        """Test workflow when a variable is missing."""
        content = "Hello {{name}}, you are {{age}}"

        variables_list = template_svc.extract_variables(content)
        assert set(variables_list) == {"age", "name"}

        # Missing 'age'
        variables = {"name": "Bob"}
        is_valid, missing = template_svc.validate_variables(content, variables)
        assert is_valid is False
        assert "age" in missing
