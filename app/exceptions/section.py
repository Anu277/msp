from app.exceptions import base as base_exceptions

class SectionNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Section not found")

class learningNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="learning not found")

class learningVideoNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="learning video not found")

class ScenarioNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Scenario not found")
        
class SectionAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed")

class DuplicateSectionNameException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Section name already exists")

class InvalidSectionTypeException(base_exceptions.CustomBaseException):
    def __init__(self):
        super().__init__(detail="Invalid section type. Must be either 'learning' or 'scenario'")

class ScenarioStepsNotProvidedException(base_exceptions.CustomBaseException):
    def __init__(self):
        super().__init__(detail="Scenario steps not provided")

class NoResultsFoundException(base_exceptions.CustomBaseException):
    def __init__(self):
        super().__init__(detail="No results found")