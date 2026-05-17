from functools import lru_cache

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = Field(default="local", alias="APP_ENV")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    debug: bool = Field(default=False, alias="DEBUG")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    database_url: str = Field(
        default="postgresql+psycopg://verve:verve@localhost:5432/verve",
        alias="DATABASE_URL",
    )

    s3_endpoint_url: str | None = Field(default="http://localhost:9000", alias="S3_ENDPOINT_URL")
    s3_access_key_id: str = Field(default="minioadmin", alias="S3_ACCESS_KEY_ID")
    s3_secret_access_key: str = Field(default="minioadmin", alias="S3_SECRET_ACCESS_KEY")
    s3_bucket_name: str = Field(default="verve-uploads", alias="S3_BUCKET_NAME")
    s3_region: str = Field(default="us-east-1", alias="S3_REGION")
    s3_use_ssl: bool = Field(default=False, alias="S3_USE_SSL")

    sqs_endpoint_url: str | None = Field(default="http://localhost:9324", alias="SQS_ENDPOINT_URL")
    sqs_queue_url: str = Field(
        default="http://localhost:9324/queue/verve-sessions",
        alias="SQS_QUEUE_URL",
    )
    aws_region: str = Field(default="us-east-1", alias="AWS_REGION")

    jwt_secret: str = Field(
        default="change-me-in-production-use-a-long-random-secret",
        alias="JWT_SECRET",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_seconds: int = Field(default=28800, alias="JWT_EXPIRE_SECONDS")

    presign_expiry_seconds: int = Field(default=900, alias="PRESIGN_EXPIRY_SECONDS")
    pipeline_version: str = Field(default="1.0.0", alias="PIPELINE_VERSION")
    sqs_queue_name: str = Field(default="verve-sessions", alias="SQS_QUEUE_NAME")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_local(self) -> bool:
        return self.app_env == "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
