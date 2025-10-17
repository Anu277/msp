from app.exceptions import base as base_exceptions

class DuplicateNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Organisation name already exists")

class OrganisationAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class OrganisationNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="organisation not found")