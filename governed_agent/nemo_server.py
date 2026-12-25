"""Run the optional NeMo API on loopback. Install nemoguardrails[server] first."""
import os
from pathlib import Path


def main():
    os.environ["NEMO_GUARDRAILS_DISABLE_CHAT_UI"] = "true"
    from nemoguardrails.server import api
    import uvicorn

    api.app.rails_config_path = os.environ.get("NEMO_CONFIG_PATH", str(Path(__file__).resolve().parent.parent / "nemo-config"))
    uvicorn.run(api.app, host=os.environ.get("NEMO_BIND_HOST", "127.0.0.1"), port=8001, log_level="warning")


if __name__ == "__main__":
    main()
