"""
Shared Cloud Database layer backed by Supabase PostgREST HTTPS API (zero external pip dependencies).
"""

from .client import SupabaseError, SupabaseRestClient, is_supabase_configured
from .repositories import (
    SupabaseAIRepository,
    SupabaseCollaborationRepository,
    SupabaseEventRepository,
    SupabaseGuestRepository,
    SupabaseTaskRepository,
    SupabaseUserRepository,
    SupabaseVendorRepository,
)

__all__ = [
    "SupabaseError",
    "SupabaseRestClient",
    "is_supabase_configured",
    "SupabaseUserRepository",
    "SupabaseEventRepository",
    "SupabaseCollaborationRepository",
    "SupabaseVendorRepository",
    "SupabaseAIRepository",
    "SupabaseGuestRepository",
    "SupabaseTaskRepository",
]
