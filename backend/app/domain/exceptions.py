"""Errors raised when an expense split violates a domain rule."""


class SplitError(ValueError):
    """Base error for invalid expense splits."""


class InvalidAmountError(SplitError):
    """Raised when an amount is not a positive integer in minor units."""


class InvalidMembersError(SplitError):
    """Raised when the members in a split are invalid."""


class SplitTotalMismatchError(SplitError):
    """Raised when exact shares do not add up to the expense amount."""
