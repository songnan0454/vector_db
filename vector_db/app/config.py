import os
import yaml
from dotenv import load_dotenv

# 自动加载项目根目录的 .env 文件（不存在时静默跳过）
load_dotenv(override=False)


def _load_yaml(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


class Settings:
    def __init__(self) -> None:
        config_path = os.environ.get("CONFIG_PATH", "config.yaml")
        cfg = _load_yaml(config_path)

        # ── App ───────────────────────────────────────────────────────
        app_cfg = cfg.get("app", {})
        self.app_host: str = os.environ.get("APP_HOST", str(app_cfg.get("host", "0.0.0.0")))
        self.app_port: int = int(os.environ.get("APP_PORT", app_cfg.get("port", 8000)))
        self.app_debug: bool = os.environ.get("APP_DEBUG", str(app_cfg.get("debug", False))).lower() == "true"

        # ── Auth ──────────────────────────────────────────────────────
        auth_cfg = cfg.get("auth", {})
        self.api_key: str = os.environ.get("API_KEY", auth_cfg.get("api_key", ""))
        self.auth_header_name: str = str(auth_cfg.get("header_name", "X-API-Key"))

        # ── OpenSearch ────────────────────────────────────────────────
        os_cfg = cfg.get("opensearch", {})
        self.opensearch_host: str = os.environ.get("OPENSEARCH_HOST", str(os_cfg.get("host", "localhost")))
        self.opensearch_port: int = int(os.environ.get("OPENSEARCH_PORT", os_cfg.get("port", 9200)))
        self.opensearch_username: str = os.environ.get("OPENSEARCH_USERNAME", str(os_cfg.get("username", "")))
        self.opensearch_password: str = os.environ.get("OPENSEARCH_PASSWORD", str(os_cfg.get("password", "")))
        self.opensearch_use_ssl: bool = os.environ.get("OPENSEARCH_USE_SSL", str(os_cfg.get("use_ssl", False))).lower() == "true"
        self.opensearch_verify_certs: bool = os.environ.get("OPENSEARCH_VERIFY_CERTS", str(os_cfg.get("verify_certs", True))).lower() == "true"
        self.opensearch_timeout: int = int(os_cfg.get("timeout", 30))

        # ── Vectorization ─────────────────────────────────────────────
        vec_cfg = cfg.get("vectorization", {})
        self.vector_model: str = str(vec_cfg.get("model", "bge-m3"))
        self.vector_api_url: str = os.environ.get("VECTOR_API_URL", str(vec_cfg.get("api_url", "")))
        self.vector_api_key: str = os.environ.get("VECTOR_API_KEY", str(vec_cfg.get("api_key", "")))
        self.vector_dimension: int = int(vec_cfg.get("dimension", 1024))
        self.vector_timeout: int = int(vec_cfg.get("timeout", 30))
        self.vector_batch_size: int = int(vec_cfg.get("batch_size", 16))

        # ── Reranker ──────────────────────────────────────────────────
        rer_cfg = cfg.get("reranker", {})
        self.reranker_enabled: bool = str(rer_cfg.get("enabled", True)).lower() == "true"
        self.reranker_model: str = str(rer_cfg.get("model", "bge-reranker"))
        self.reranker_api_url: str = os.environ.get("RERANKER_API_URL", str(rer_cfg.get("api_url", "")))
        self.reranker_timeout: int = int(rer_cfg.get("timeout", 5))
        self.reranker_batch_size: int = int(rer_cfg.get("batch_size", 16))
        self.reranker_candidates: int = int(rer_cfg.get("rerank_candidates", 30))

        # ── Chunking ──────────────────────────────────────────────────
        chunk_cfg = cfg.get("chunking", {})
        self.chunk_default_max_length: int = int(chunk_cfg.get("default_max_length", 500))
        self.chunk_default_overlap_length: int = int(chunk_cfg.get("default_overlap_length", 50))
        self.chunk_default_delimiter: str = str(chunk_cfg.get("default_delimiter", "\n\n"))
        self.chunk_enable_preprocessing: bool = bool(chunk_cfg.get("enable_preprocessing", True))


settings = Settings()
