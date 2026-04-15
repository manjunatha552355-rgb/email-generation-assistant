"""Server entry point for the Email Generation Assistant web app."""

import uvicorn


def main():
    """Start the web server."""
    uvicorn.run(
        "src.web.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
