"""
Data Access Layer Package - Database CRUD Operations
Encapsulates all database interactions to prevent raw SQL in controllers.
Follows the Data Access Object (DAO) pattern.
"""

from src.data_access.user_dal import UserDAL
from src.data_access.resource_dal import ResourceDAL

__all__ = ['UserDAL', 'ResourceDAL']
