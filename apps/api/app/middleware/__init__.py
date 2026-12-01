"""Middleware package — autenticacion, CORS extra, etc."""
from app.middleware.auth import AuthMiddleware

__all__ = ["AuthMiddleware"]
