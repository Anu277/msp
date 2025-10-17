from app.exceptions import base as base_exceptions

class SuggestedSearchDuplicatePromptException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Suggested search prompt already exists")

class SearchAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class SuggestedSearchNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Suggested search prompt not found")

class SearchLogNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Search log not found")