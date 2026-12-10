import uvicorn

from .config import get_config

if __name__ == "__main__":
    config = get_config()
    uvicorn.run(
        "customer_service.main:app",
        host="0.0.0.0",
        port=config.app_port,
    )
