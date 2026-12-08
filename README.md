# Declutter Junk Removal — website

Static site for thedeclutterteam.com. Hosted on Vercel; every push to `main` redeploys.

## Update the site
1. Edit content (phone, services, towns, FAQs, reviews) at the top of `build.py`.
2. Add photos to `photos/` — see `photos/README.md` for file names.
3. Rebuild: `pip3 install Pillow` (once), then `python3 build.py`.
4. Commit and push — Vercel publishes the new `site/` folder automatically.

## Quote form
Requests go to the Declutter OS app (`form_endpoint` in `build.py`), where each one becomes
a new lead with its photos and sends a phone alert to owners/managers. If sending fails, the
customer keeps their answers and sees call/text buttons. Only the web addresses listed in
`WEBSITE_ORIGINS` (declutter-os, `src/lib/website-lead.ts`) are accepted.
