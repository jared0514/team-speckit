class AppError(Exception):
    """An expected failure with an actionable message for the current user."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message
