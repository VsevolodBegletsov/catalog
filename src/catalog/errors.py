class CatalogError(Exception):
    message = "Error"

    def __init__(self, message: str | None = None):
        super().__init__(message or self.default_message)


class InvalidEntityError(CatalogError):
    default_message = "Invalid Entity"


class DuplicateIDError(CatalogError):
    default_message = "Duplicated ID"


class ObjectNotFoundError(CatalogError):
    default_message = "Object not found"


class InvalidVersionFormatError(CatalogError):
    default_message = "Invalid version format"


class DamagedFileError(CatalogError):
    default_message = "Damaged file"
