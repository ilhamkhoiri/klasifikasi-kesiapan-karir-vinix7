"""Entry point Vercel Serverless Function untuk REST API Flask VINIX7."""

from backend.app import app

# Vercel Python Runtime secara otomatis mengenali objek WSGI bernama `app`
__all__ = ["app"]
