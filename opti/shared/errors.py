"""Custom exception hierarchy for Opti."""


class OptiException(Exception):
    """Base exception for all Opti errors."""
    pass


class DatabaseError(OptiException):
    """Database-related errors."""
    pass


class ValidationError(OptiException):
    """Input or data validation errors."""
    pass


class NotFoundError(OptiException):
    """Requested resource was not found."""
    pass


class ConfigurationError(OptiException):
    """Configuration loading or parsing errors."""
    pass


class LLMError(OptiException):
    """LLM provider or response errors."""
    pass


class SyncError(OptiException):
    """External synchronization errors."""
    pass


class ConflictError(OptiException):
    """Conflict detection or resolution errors."""
    pass


class UnauthorizedError(OptiException):
    """Authentication or authorization errors."""
    pass


class ServiceUnavailableError(OptiException):
    """Service temporarily unavailable."""
    pass


class MigrationError(DatabaseError):
    """Database migration errors."""
    pass


class RepositoryError(DatabaseError):
    """Repository operation errors."""
    pass


class AgentValidationError(LLMError):
    """LLM response validation failed."""
    pass


class RateLimitError(LLMError):
    """LLM provider rate limit exceeded."""
    pass


class ExternalAPIError(OptiException):
    """Errors from external API integrations."""
    pass


class BusinessRuleError(ValidationError):
    """Business rule violation errors."""
    pass


class InvalidStateTransitionError(BusinessRuleError):
    """Invalid state transition attempted."""
    pass


class DuplicateResourceError(ValidationError):
    """Resource already exists."""
    pass


class TimeoutError(OptiException):
    """Operation timed out."""
    pass


class BackupError(OptiException):
    """Backup or restore errors."""
    pass


class LocalizationError(OptiException):
    """Localization or translation errors."""
    pass


class SerializationError(OptiException):
    """Serialization or deserialization errors."""
    pass


class DependencyInjectionError(OptiException):
    """Dependency resolution errors."""
    pass


class HealthCheckError(OptiException):
    """Health check failed."""
    pass


class AppStartupError(OptiException):
    """Application startup failed."""
    pass


class InvalidConfigurationError(ConfigurationError):
    """Configuration values are invalid."""
    pass


class MissingConfigurationError(ConfigurationError):
    """Required configuration is missing."""
    pass


class FeatureDisabledError(OptiException):
    """Requested feature is disabled by configuration."""
    pass


class UserFacingError(OptiException):
    """Error safe to display directly to the user."""
    pass


class InternalError(OptiException):
    """Unexpected internal application error."""
    pass
