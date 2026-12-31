import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", ""))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    neo4j_uri: str = field(default_factory=lambda: os.getenv("NEO4J_URI", ""))
    neo4j_user: str = field(default_factory=lambda: os.getenv("NEO4J_USER", "neo4j"))
    neo4j_password: str = field(default_factory=lambda: os.getenv("NEO4J_PASSWORD", ""))
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("DATA_DIR", BACKEND / "var")))
    model_dir: Path = field(default_factory=lambda: Path(os.getenv("MODEL_DIR", BACKEND / "saved_models")))
    cors_origins: str = field(default_factory=lambda: os.getenv("CORS_ORIGINS", "http://localhost:5173"))
    token_minutes: int = field(default_factory=lambda: int(os.getenv("TOKEN_MINUTES", "120")))
    max_upload_mb: int = field(default_factory=lambda: int(os.getenv("MAX_UPLOAD_MB", "20")))
    max_accounts: int = field(default_factory=lambda: int(os.getenv("MAX_ACCOUNTS", "5000")))

    def __post_init__(self):
        if self.env == "production" and len(self.secret_key) < 32:
            raise RuntimeError("SECRET_KEY of at least 32 characters is required in production")
        if not self.secret_key:
            # Random per process: tokens expire on restart, and no secret is ever shipped.
            self.secret_key = os.urandom(32).hex()
        self.data_dir = Path(self.data_dir)
        self.model_dir = Path(self.model_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
