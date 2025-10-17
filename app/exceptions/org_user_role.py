from app.exceptions import base as base_exceptions

class DuplicateNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Role name already exists for this organisation")

class NotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Role not found")

class AssignmentNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="assignments not found")

class RoleAccessException(base_exceptions.CustomBaseException):
    def __init__(self):
        super().__init__(detail="You do not have permission to access this resource")