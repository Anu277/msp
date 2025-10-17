from app.exceptions import base as base_exceptions

class DuplicateNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Activity name already exists")

class ActivityAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class NoActivityLogFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Activity log not found")