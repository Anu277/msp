from app.exceptions import base as base_exceptions

class UserAccessException(base_exceptions.NotAllowedException):
    def __init__(self):
        super().__init__(detail="User is not allowed to access")

class UserNotFoundException(base_exceptions.NotFoundException):
    description = "Nothing matches the given User"

    def __init__(self):
        super().__init__(detail="User not found")

class PasswordEmailNotMatchException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Wrong email or Password given")

class DuplicateEmailException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="User with this email already exists")

class InvalidInputException(base_exceptions.DuplicateResourceException):
    def __init__(self):
        super().__init__(detail="Email should be provided")

class UpdatePasswordRequiresOldPasswordException(base_exceptions.BadRequestException):
    description = "Old password is required to change password"

    def __init__(self):
        super().__init__(detail="Old password is required to change password")

class UserAlreadyActiveException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="User is already active")

class InvalidFileExtensionException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Invalid file type. Only JPG, JPEG, and PNG files are allowed")

class FileSizeTooLargeException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="File size is too large. Limit is 5MB")

class PasswordEmailNotMatchException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Passwprd or email does not match")

class UnsecurePasswordException(base_exceptions.BadRequestException):
    def __init__(self, warnings: list[str]):
        super().__init__(
            detail=f"The following security validations failed: [{', '.join(warnings)}]",
            fields={"password": warnings},
        )

class UserAlreadyExists(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="User already exists")

class UserFavoriteNotFoundException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="User favorites not found")