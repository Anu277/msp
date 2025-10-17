from app.exceptions import base as base_exceptions

class VideoNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="video not found")