"""Entry point — run with: python main.py"""

import logging
import uvicorn

from shopify_claude.config import settings
from shopify_claude.webhook_server import app  # noqa: F401 — imported for side effects

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

if __name__ == "__main__":
    uvicorn.run(
        "shopify_claude.webhook_server:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level=settings.log_level,
    )
