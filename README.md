# Meridian — Personalized WhatsApp Invitation Generator

Generates a unique invitation image per lead (guest name + discount code baked
into the navy panel) and serves it at a URL, so GoHighLevel can drop the URL
straight into a WhatsApp template **header image link**.

## Files
- `base.png`        — the static Meridian invitation (1200×1200)
- `meridian_invite.py` — image generator (overlay name + code)
- `app.py`          — Flask endpoint (`/invite.png`)
- `fonts/`          — Playfair Display (serif) + Montserrat (sans)

## Run
    pip install -r requirements.txt
    gunicorn app:app -b 0.0.0.0:8000

Test: http://localhost:8000/invite.png?name=Carlos%20Benitez&code=MRD-7K2Q

## Deploy (any of)
- Render / Railway / Fly: push repo, start command `gunicorn app:app`
- A small VPS behind Nginx/Caddy on your domain (e.g. invites.meridian.rent)
Point a subdomain at it and you're done.

## GHL wiring (WhatsApp)
1. Create a custom field `discount_code` (Single Line Text). Generate the code
   once per lead in the workflow and store it (or let the endpoint derive a
   stable one from the contact via `&seed={{contact.id}}`).
2. Optionally store the full image URL in a custom field, e.g.:
   https://invites.meridian.rent/invite.png?name={{contact.first_name}}&code={{contact.discount_code}}
3. In the WhatsApp template, map that URL to the **header media link**.
   Passing a link per send avoids reused/expired media-handle errors.

## Security
Set `INVITE_TOKEN=<secret>` to require `&token=<secret>` on requests.

## Layouts
- `&layout=landscape` (default) → 2292×1200, 1.91:1, use for the **WhatsApp header**
- `&layout=square` → 1200×1200, use for Instagram / email

## Quick test after deploy
https://YOUR_DOMAIN/invite.png?name=Carlos%20Benitez&code=MRD-7K2Q
https://YOUR_DOMAIN/invite.png?name=Carlos%20Benitez&layout=square
