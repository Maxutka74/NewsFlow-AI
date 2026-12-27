from curl_cffi.requests.exceptions import (
    Timeout,
    ConnectionError,
)

RETRYABLE_WEBSITE_ERRORS = (
    Timeout,
    ConnectionError,
)