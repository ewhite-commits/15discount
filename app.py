"""
Meridian invitation endpoint.

Serves a personalized PNG per request so GoHighLevel can pass the URL directly
into a WhatsApp template *header image link* (one fresh link per lead — which
also sidesteps the expired/reused Meta media-handle problem).

Run locally:
    pip install -r requirements.txt
    gunicorn app:app -b 0.0.0.0:8000        # or: flask --app app run

Endpoint:
    GET /invite.png?name=<guest>&code=<CODE>[&token=<secret>]

    name   guest name (required). URL-encode it; spaces/accents are fine.
    code   discount code (recommended: generate once in GHL and store it on the
           contact, then pass it here so it never changes between fetches).
    token  optional shared secret; set INVITE_TOKEN env var to require it.

GHL usage:
    https://invites.meridian.rent/invite.png?name={{contact.first_name}}%20{{contact.last_name}}&code={{contact.discount_code}}
"""

import hashlib
import os
from flask import Flask, request, Response, abort

from meridian_invite import generate_bytes, make_code

app = Flask(__name__)

REQUIRED_TOKEN = os.environ.get("INVITE_TOKEN")  # leave unset to disable auth


def deterministic_code(seed, prefix="MRD"):
    """Stable code from a seed (e.g. contact id or name) when none is supplied,
    so repeated fetches of the same lead always return the same code."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    h = hashlib.sha256(seed.encode("utf-8")).digest()
    return f"{prefix}-" + "".join(alphabet[b % len(alphabet)] for b in h[:4])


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
            # Meta fetches the header media at send time; allow it to cache the
            # per-lead URL but not forever (in case you tweak the base art).
            "Cache-Control": "public, max-age=86400",
            "Content-Disposition": f'inline; filename="meridian-{code}.png"',
        },
    )


@app.route("/health")
def health():
    return {"ok": True}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
