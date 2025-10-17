from app.exceptions import base as base_exceptions

class DuplicateNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Module name already exists")

class ModuleAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class ModuleNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Module not found")
    
class CannotDeleteModuleException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="Module cannot be deleted as it consists sections")