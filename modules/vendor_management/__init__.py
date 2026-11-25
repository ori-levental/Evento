"""
Standalone Vendor Management package (Epic: Vendor Management).
Zero dependencies on other project modules.
"""

from .models import PAYMENT_STATUSES, VENDOR_CATEGORIES, Vendor
from .repository import SQLiteVendorRepository, VendorRepository
from .service import VendorManagementService, VendorNotFoundError, VendorPermissionError
from .validators import VendorValidationError, validate_vendor_data

__all__ = [
    "PAYMENT_STATUSES",
    "VENDOR_CATEGORIES",
    "Vendor",
    "VendorRepository",
    "SQLiteVendorRepository",
    "VendorManagementService",
    "VendorNotFoundError",
    "VendorPermissionError",
    "VendorValidationError",
    "validate_vendor_data",
]
