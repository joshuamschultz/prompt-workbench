"""
Base SQLAlchemy model class.

This module provides the declarative base for all database models.
"""

from sqlalchemy.ext.declarative import declarative_base

# Create the declarative base class
Base = declarative_base()
