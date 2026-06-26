"""A tiny module seeded with deliberate contradictions for the audit demo."""


def is_even(n):
    """Return True if n is even."""
    return n % 2 == 1            # contradiction: this tests ODD, not even


def sorted_names(names):
    """Return the names sorted in ascending alphabetical order."""
    return sorted(names, reverse=True)   # contradiction: docstring says ascending


DEFAULT_TIMEOUT = 30            # "default timeout is 30 seconds"


def connect(host, timeout=60):
    """Connect to host. The default timeout is 30 seconds."""
    # contradiction: docstring says 30s default, signature/default is 60
    return (host, timeout)


def add_tax(price):
    """Add 8.25% sales tax and return the gross price."""
    return price - price * 0.0825        # contradiction: subtracts tax


def safe_divide(a, b):
    """Never raises; returns 0 when dividing by zero."""
    return a / b                          # contradiction: will raise on b == 0
