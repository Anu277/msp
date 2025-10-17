from app.exceptions import base as base_exceptions

class NotFoundException(base_exceptions.NotFoundException):
    description = "Nothing matches the given User"

    def __init__(self):
        super().__init__(detail="certificate not found")