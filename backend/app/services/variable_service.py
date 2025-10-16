"""
Service for detecting and extracting variables from prompt content.
"""

import re
from typing import List


class VariableDetectionService:
    """Service for variable detection in prompts."""

    # Regex pattern: {{variable_name}}
    # Allows: letters, numbers, underscores, hyphens
    VARIABLE_PATTERN = re.compile(r'\{\{([a-zA-Z0-9_-]+)\}\}')

    def extract_variables(self, content: str) -> List[str]:
        """
        Extract all unique variables from content.

        Args:
            content: Prompt content text

        Returns:
            List of unique variable names (sorted alphabetically)

        Examples:
            >>> extract_variables("Hello {{name}}, welcome to {{city}}!")
            ['city', 'name']

            >>> extract_variables("{{topic}} - {{topic}} - {{tone}}")
            ['tone', 'topic']
        """
        if not content:
            return []

        # Find all matches
        matches = self.VARIABLE_PATTERN.findall(content)

        # Get unique variables (preserve case, remove duplicates)
        unique_vars = list(dict.fromkeys(matches))

        # Sort alphabetically (case-insensitive)
        unique_vars.sort(key=str.lower)

        return unique_vars

    def validate_variable_name(self, name: str) -> bool:
        """
        Validate if a variable name is valid.

        Args:
            name: Variable name to validate

        Returns:
            True if valid, False otherwise
        """
        if not name:
            return False

        # Must match pattern (alphanumeric, underscore, hyphen only)
        return bool(re.match(r'^[a-zA-Z0-9_-]+$', name))


variable_service = VariableDetectionService()
