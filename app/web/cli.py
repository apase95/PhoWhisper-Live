"""Loopback-only launcher; help does not import Gradio or model code."""

import argparse
import os


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local PhoWhisper Gradio UI")
    parser.add_argument(
        "--port", type=int, default=7860, help="Local port (default: 7860)"
    )
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    from app.web.app import build_app

    build_app().launch(
        server_name="127.0.0.1", server_port=args.port, share=False, show_error=False
    )
