from app.exceptions import base as base_exceptions

class MissingAuthorizationTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Authorization token is missing")


class DecodeTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Token is invalid")


class ExpiredTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Token is expired")

class AccessTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Access token is invalid")

class MissingActivateTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Activate token is missing")


class MissingResetPasswordCodeException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Reset password code is missing")


class BearerTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Bearer token is invalid")


class NotFoundInviteTokenException(base_exceptions.NotFoundException):
    description = "Nothing matches the given invite token."

    def __init__(self):
        super().__init__(detail="Invite token is not found")


class InviteTokenNotAssociatedWithUserException(base_exceptions.ForbiddenException):
    def __init__(self):
        super().__init__(detail="Invite token is not associated with user")


class NotFoundActivateAccountTokenException(base_exceptions.NotFoundException):
    description = "Nothing matches the given activate account token."

    def __init__(self):
        super().__init__(detail="Activate account token is not found")


class ActivateAccountTokenNotAssociatedWithUserException(
    base_exceptions.ForbiddenException
):
    def __init__(self):
        super().__init__(detail="Activate account token is not associated with user")


class NotFoundResetPasswordCodeException(base_exceptions.NotFoundException):
    description = "Nothing matches the given reset password code."

    def __init__(self):
        super().__init__(detail="Reset password code is not found")


class ResetPasswordTokenNotAssociatedWithUserException(
    base_exceptions.ForbiddenException
):
    def __init__(self):
        super().__init__(detail="Reset password token is not associated with user")


class InvalidTokenScopeException(base_exceptions.BadRequestException):
    def __init__(self, scope: str, available_scopes: list[str]):
        super().__init__(
            detail=f"Token scope {scope} is invalid. Available scopes: {', '.join(available_scopes)}"
        )


class RateLimitExceeded(base_exceptions.TooManyRequestsException):
    def __init__(self, scope: str, rate_limit: int, window_minutes: int):
        super().__init__(
            detail=f"Rate limit exceeded. {scope} is limited to {rate_limit} requests per {window_minutes} minutes"
        )


class EntityTokenMismatchException(base_exceptions.ForbiddenException):
    def __init__(self, given_entity: str, expected_entity: str):
        super().__init__(
            detail=f"Token entity mismatch."
            f" Expected {expected_entity}, given {given_entity} in order to use this."
        )


class TokenNotFoundException(base_exceptions.NotFoundException):
    def __init__(self):
        super().__init__(detail="Token not found")


class ResetPasswordTokenAlreadyUsedException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Reset password token is already used")


class DifferentTokenScopeRequiredException(base_exceptions.ForbiddenException):
    def __init__(self, expected_scope: str, given_scope: str):
        super().__init__(
            detail=f"Token scope mismatch. Expected {expected_scope}, given {given_scope}"
        )


class InviteTokenAlreadyUsedException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Invite token is already used")


class InvalidTokenException(base_exceptions.BadRequestException):
    def __init__(self):
        super().__init__(detail="Token expired and invalid")
