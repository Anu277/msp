from app.exceptions import base as base_exceptions

class DuplicateNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Department name already exists")

class DepartmentAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class DepartmentNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="department not found")