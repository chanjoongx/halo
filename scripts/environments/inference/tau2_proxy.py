"""The headers every runner sends to the tau2 agent server (``modal_tau2_server.py``), which takes a request only with
the workspace's Modal proxy token: ``TAU2_PROXY_TOKEN`` holds it as ``<Modal-Key>.<Modal-Secret>``, the form the demo's
``DEMO_PROXY_TOKEN`` has."""

import os


def proxy_headers() -> dict[str, str]:
    """Modal's proxy headers from ``TAU2_PROXY_TOKEN``; raises SystemExit when it is unset or has no secret part, since
    the server answers 401 to a request without them."""
    key, _, secret = os.environ.get("TAU2_PROXY_TOKEN", "").strip().partition(".")
    if not (key and secret):
        raise SystemExit(
            "set TAU2_PROXY_TOKEN to the workspace's Modal proxy token as <Modal-Key>.<Modal-Secret>: the tau2 agent"
            " server requires Modal's proxy auth"
        )
    return {"Modal-Key": key, "Modal-Secret": secret}
