"""Custom exceptions for the congress stock tracker"""


class CongressAPIError(Exception):
    """Base class for every error the tracker raises on purpose

    The user interface catches this one type, so any subclass is shown as a
    friendly message instead of a traceback.
    """


class NetworkError(CongressAPIError):
    """Raised when the data service cannot be reached or refuses the request"""


class DataFormatError(CongressAPIError):
    """Raised when the service sends data the tracker cannot understand"""
