"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # Monday.com
    monday_api_key: str
    monday_board_id: str
    monday_status_column_id: str = "status"
    monday_email_column_id: str = "email"
    monday_project_name_column_id: str = "name"
    monday_item_value_column_id: str = "item_value"

    # Gmail
    gmail_client_id: str
    gmail_client_secret: str
    gmail_refresh_token: str
    gmail_sender_email: str = "orders@goodstoneinc.com"

    # ParcelPro
    parcelpro_email: str
    parcelpro_password: str

    # Sender address
    sender_name: str = "GOODSTONE"
    sender_street: str
    sender_city: str
    sender_state: str
    sender_zip: str
    sender_phone: str

    # Notification
    notification_email: str = "blake@goodstoneinc.com"

    # Application
    database_url: str = "sqlite:///./orders.db"
    log_level: str = "INFO"
    environment: str = "development"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
