import requests
import cbor
import time
from utils.response import Response
import re

MAX_SIZE = 1000000

ALLOWED_CONTENT_TYPES = re.compile(
    r".*(text/html|text/plain|text/xml|application/xml|application/xhtml\+xml|application/rss\+xml|application/atom\+xml|application/rdf\+xml)(?!.*application/x-rpm).*"
)

def download(url, config, logger=None):
    host, port = config.cache_server
    resp = requests.get(
        f"http://{host}:{port}/",
        params=[("q", f"{url}"), ("u", f"{config.user_agent}")], allow_redirects=False)
    # * https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/204
    try:
        # handle redirects and add it back to the frontier via the scraper
        if resp.status_code / 100 == 3:
            response_new_location = resp.headers["location"]
            print("REDIRECT OCCURED TO", response_new_location)
            resp_dict = cbor.loads(resp.content)
            resp_dict["url"] = response_new_location
            return Response(resp_dict)
    except Exception:
        print("Redirects handling failed")
        resp = requests.get(
            f"http://{host}:{port}/",
            params=[("q", f"{url}"), ("u", f"{config.user_agent}")])
    # if there is not content as mentioned in the documentation above skip it
    if resp.status_code == 204:
        logger.error(f"Empty response {resp} with url {url}.")
        return Response({
            "error": f"Spacetime Response error {resp} with url {url}.",
            "status": resp.status_code,
            "url": url})
    response_type = resp.headers.get('Content-Type', "")
    # if the content type is not allowed, skip it
    if not ALLOWED_CONTENT_TYPES.match(response_type):
        logger.error(f"Invalid Content-Type: {response_type}")
        return Response({
            "error": f"Invalid Content-Type: {response_type}",
            "status": 400,
            "url": url})
    try:
        response_length = int(resp.headers.get("Content-Length", 0))
    except Exception:
        response_length = 0
    # if the content is too big, skip it
    if response_length > 5 * 1024 * 1024:
        return Response({
            "error": f"TOO BIG {resp} with url {url}.",
            "status": 400,
            "url": url})
    try:
        if resp and resp.content:
            return Response(cbor.loads(resp.content))
    except (EOFError, ValueError) as e:
        pass
    logger.error(f"Spacetime Response error {resp} with url {url}.")
    return Response({
        "error": f"Spacetime Response error {resp} with url {url}.",
        "status": resp.status_code,
        "url": url})
