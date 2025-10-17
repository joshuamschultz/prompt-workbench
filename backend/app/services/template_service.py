"""
Template service for parsing and injecting variables into prompt templates.

This service handles:
- Extracting {{variable}} placeholders from prompt content
- Injecting variable values into templates
- Validating that all required variables are provided
"""

import re
from typing import List, Dict, Any, Tuple


class TemplateService:
    """Service for template variable handling."""

    # Regex pattern for matching {{variable_name}} with optional whitespace
    # Captures alphanumeric characters, underscores, and hyphens
    VARIABLE_PATTERN = r'\{\{\s*([a-zA-Z0-9_-]+)\s*\}\}'

    def extract_variables(self, content: str) -> List[str]:
        """
        Extract all unique variables from content.

        Args:
            content: Prompt content containing {{variable}} placeholders

        Returns:
            List of unique variable names, sorted alphabetically

        Examples:
            >>> svc = TemplateService()
            >>> svc.extract_variables("Hello {{name}}, you are {{age}} years old")
            ['age', 'name']

            >>> svc.extract_variables("{{x}} and {{x}}")  # Duplicates removed
            ['x']

            >>> svc.extract_variables("No variables here")
            []
        """
        if not content:
            return []

        # Find all matches
        matches = re.findall(self.VARIABLE_PATTERN, content)

        # Strip whitespace and get unique values
        variables = set(match.strip() for match in matches)

        # Return sorted list
        return sorted(variables)

    def inject_variables(self, content: str, variables: Dict[str, Any]) -> str:
        """
        Inject variable values into template.

        Args:
            content: Prompt content with {{variable}} placeholders
            variables: Dictionary of variable name -> value

        Returns:
            Content with all variables replaced with their values

        Examples:
            >>> svc = TemplateService()
            >>> svc.inject_variables("Hello {{name}}", {"name": "Alice"})
            'Hello Alice'

            >>> svc.inject_variables("{{x}} {{x}}", {"x": "hi"})  # Multiple occurrences
            'hi hi'
        """
        if not content:
            return content

        result = content

        # Replace each variable with its value
        for var_name, var_value in variables.items():
            # Handle whitespace: match both {{var}} and {{ var }}
            pattern = r'\{\{\s*' + re.escape(var_name) + r'\s*\}\}'
            result = re.sub(pattern, str(var_value), result)

        return result

    def validate_variables(
        self,
        content: str,
        variables: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate that all required variables are provided.

        Args:
            content: Prompt content with {{variable}} placeholders
            variables: Dictionary of variable name -> value

        Returns:
            Tuple of (is_valid, list_of_missing_variables)
            - is_valid: True if all variables are provided with non-empty values
            - list_of_missing_variables: List of variable names that are missing or empty

        Examples:
            >>> svc = TemplateService()
            >>> svc.validate_variables("Hello {{name}}", {"name": "Alice"})
            (True, [])

            >>> svc.validate_variables("Hello {{name}}", {})
            (False, ['name'])

            >>> svc.validate_variables("{{x}} {{y}}", {"x": "hi"})
            (False, ['y'])

            >>> svc.validate_variables("{{x}}", {"x": ""})  # Empty value
            (False, ['x'])

            >>> svc.validate_variables("{{x}}", {"x": "hi", "y": "extra"})  # Extra vars ignored
            (True, [])
        """
        # Extract all required variables from content
        required_variables = self.extract_variables(content)

        # Check which variables are missing or empty
        missing_variables = []
        for var_name in required_variables:
            # Check if variable is provided
            if var_name not in variables:
                missing_variables.append(var_name)
                continue

            # Check if value is not empty
            value = variables[var_name]
            if value is None or (isinstance(value, str) and not value.strip()):
                missing_variables.append(var_name)

        # Return validation result
        is_valid = len(missing_variables) == 0
        return is_valid, sorted(missing_variables)


# Singleton instance for convenient usage
template_service = TemplateService()
