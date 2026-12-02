"""Optional shared-workspace login for HTTPS deployments; disabled for local use."""
import base64
import hmac
import os
from starlette.responses import Response


def install(app, allow_anonymous=False):
    password = '' if allow_anonymous else os.getenv('CYCLESCOPE_ACCESS_PASSWORD', '')
    user = os.getenv('CYCLESCOPE_ACCESS_USER', 'reviewer')
    minimum = max(1, int(os.getenv('CYCLESCOPE_ACCESS_MIN_LENGTH', '16')))
    if os.getenv('CYCLESCOPE_PUBLIC') == '1' and not allow_anonymous and len(password) < minimum:
        raise RuntimeError(f'Public hosting requires CYCLESCOPE_ACCESS_PASSWORD with at least {minimum} characters.')

    @app.middleware('http')
    async def workspace_login(request, call_next):
        if password:
            try:
                scheme, value = request.headers.get('authorization', '').split(' ', 1)
                supplied_user, supplied_password = base64.b64decode(value, validate=True).decode().split(':', 1)
                valid = scheme.lower() == 'basic' and hmac.compare_digest(supplied_user.encode(), user.encode()) and hmac.compare_digest(supplied_password.encode(), password.encode())
            except (ValueError, UnicodeError): valid = False
            if not valid:
                return Response('Sign in to CycleScope', status_code=401,
                                headers={'WWW-Authenticate': 'Basic realm="CycleScope", charset="UTF-8"', 'Cache-Control':'no-store'})
        if (password or allow_anonymous) and request.method not in ('GET','HEAD','OPTIONS'):
            from urllib.parse import urlsplit
            origin = request.headers.get('origin')
            if request.headers.get('sec-fetch-site') == 'cross-site' or (origin and urlsplit(origin).netloc != request.headers.get('host')):
                return Response('Cross-site edits are not allowed', status_code=403)
        response = await call_next(request)
        # Research responses and corrections must not enter shared public caches.
        if request.url.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'private, no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response
