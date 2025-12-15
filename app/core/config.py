import os
from dataclasses import dataclass, field
from PyQt6.QtCore import QSettings


@dataclass
class DatabaseSettings:
    host: str = field(default_factory=lambda: os.getenv("DB_HOST", "192.168.31.206"))
    port: int = field(default_factory=lambda: int(os.getenv("DB_PORT", "3306")))
    user: str = field(default_factory=lambda: os.getenv("DB_USER", "root"))
    password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", "root"))
    name: str = field(default_factory=lambda: os.getenv("DB_NAME", "service-center"))


@dataclass
class AppConfig:
    db: DatabaseSettings = field(default_factory=DatabaseSettings)
    company_name: str = "Почини сам"

    ORGANIZATION_NAME = "ServiceCenterApp"
    APPLICATION_NAME = "TicketManager"

    @staticmethod
    def _get_settings() -> "QSettings":
        return QSettings(AppConfig.ORGANIZATION_NAME, AppConfig.APPLICATION_NAME)

    @property
    def last_username(self) -> str | None:
        settings = self._get_settings()
        value = settings.value("auth/last_username", None)
        if isinstance(value, str) and value:
            return value
        return None

    @last_username.setter
    def last_username(self, username: str | None) -> None:
        settings = self._get_settings()
        if username:
            settings.setValue("auth/last_username", username)
        else:
            settings.remove("auth/last_username")


app_config = AppConfig()

