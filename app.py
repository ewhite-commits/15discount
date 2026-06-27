"""
Meridian invitation endpoint.
Serves a personalized PNG per request, plus the matching discount code.
"""

import hashlib
import os
from flask import Flask, request, Response, abort

from meridian_invite import generate_bytes, make_code

app = Flask(__name__)

REQUIRED_TOKEN = os.environ.get("INVITE_TOKEN")  # leave unset to disable auth


def deterministic_code(seed, prefix="MRD"):
    """Stable code from a seed (e.g. contact id), so the same lead always
    gets the same code on the image and from /code."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    h = hashlib.sha256(seed.encode("utf-8")).digest()
    return f"{prefix}-" + "".join(alphabet[b % len(alphabet)] for b in h[:4])


@app.route("/")
def home():
    return "Meridian invite service is running. Use /invite.png?name=...", 200


@app.route("/invite.png")
def invite():
    if REQUIRED_TOKEN and request.args.get("token") != REQUIRED_TOKEN:
        abort(403)

    name = request.args.get("name", "").strip()
    if not name:
        abort(400, "missing name")

    code = request.args.get("code", "").strip()
    if not code:
        seed = request.args.get("seed", "").strip() or name
        code = deterministic_code(seed)

    layout = request.args.get("layout", "landscape")
    if layout not in ("landscape", "square"):
        layout = "landscape"
    png, code = generate_bytes(name, code, layout=layout)
    return Response(
        png,
        mimetype="image/png",
        headers={
            "Cache-Control": "public, max-age=86400",
            "Content-Disposition": f'inline; filename="meridian-{code}.png"',
        },
    )


@app.route("/code")
def code():
    if REQUIRED_TOKEN and request.args.get("token") != REQUIRED_TOKEN:
        abort(403)
    explicit = request.args.get("code", "").strip()
    if explicit:
        c = explicit.upper()
    else:
        seed = request.args.get("seed", "").strip() or request.args.get("name", "").strip()
        c = deterministic_code(seed)
    return {"code": c}


@app.route("/health")
def health():
    return {"ok": True}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
