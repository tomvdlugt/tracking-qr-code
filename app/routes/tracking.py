from flask import Blueprint, app, redirect, request, current_app
from app.extensions import limiter, clicks
import random
from urllib.parse import urlencode

from app.persistence import record_click

bp = Blueprint("tracking", __name__)


def target_for(tag):
    """TARGET_URL, with ?verkoopcode=<tag> for known tags."""
    url = current_app.config["TARGET_URL"]
    if tag not in current_app.config["ALLOWED_TAGS"]:
        return url
    # ponytail: assumes TARGET_URL has no query string of its own
    return f"{url.rstrip('/')}?{urlencode({'verkoopcode': tag})}"

@bp.route("/t/", defaults={"tag": None})
@bp.route("/t/<tag>")
# Disabled limiter to check if its really needed
# @limiter.limit(lambda: current_app.config["TRACK_ROUTE_LIMIT"])
def track(tag):
    tag = (tag or "").lower().strip("/")
    ua = request.headers.get("User-Agent", "").lower()
    target = current_app.config["TAG_TARGET_URLS"].get(tag) or target_for(tag)

    # Skip known crawlers and bots
    bots = ["bot", "crawl", "spider", "facebookexternalhit", "whatsapp", "discord"]
    if any(b in ua for b in bots):
        current_app.logger.warning(f"Ignored bot UA: {ua[:80]}")
        return redirect(target, code=302)

    if tag in current_app.config["ALLOWED_TAGS"]:
        clicks.labels(tag=tag).inc()
        if random.random() < 0.1:
            current_app.logger.info(f"Counted tag: {tag}")
        record_click(tag, current_app.config["DB_PATH"])
    else:
        current_app.logger.info(f"Ignored tag: {tag!r}")

    return redirect(target, code=302)
