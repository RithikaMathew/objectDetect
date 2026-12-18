"""Shared public entrance to the ONE existing local CycleScope API.

No background processing or state writes here: every edit goes to port 8100.
"""
from contextlib import asynccontextmanager
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask
from .access import install
from starlette.middleware.gzip import GZipMiddleware

HOP_HEADERS = {'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade'}


def create_app(transport=None):
    if os.getenv('CYCLESCOPE_PUBLIC') != '1':
        raise RuntimeError('Sharing requires CYCLESCOPE_PUBLIC=1')

    @asynccontextmanager
    async def lifespan(app):
        async with httpx.AsyncClient(base_url='http://127.0.0.1:8100',
                timeout=httpx.Timeout(1800, connect=10), trust_env=False, transport=transport) as client:
            app.state.client = client
            yield

    app = FastAPI(title='CycleScope shared review', lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(GZipMiddleware,minimum_size=2048,compresslevel=3)
    anonymous = os.getenv('CYCLESCOPE_SHARE_ANONYMOUS') == '1'
    read_only = anonymous and os.getenv('CYCLESCOPE_PUBLIC_EDITS') != '1'
    install(app, allow_anonymous=anonymous)

    @app.api_route('/api/{path:path}',methods=['GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS'])
    async def proxy(path: str, request: Request):
        if read_only and request.method not in ('GET','HEAD','OPTIONS'):
            return PlainTextResponse('Public viewing only. Use your team launcher to edit.',status_code=403)
        if request.method not in ('GET','HEAD','OPTIONS') and (path.strip('/')=='jobs' or path.rstrip('/').endswith(('/resume-result-import','/cancel-remote','/video-storage'))):
            return PlainTextResponse('Submit processing from your own team launcher.',status_code=403)
        # Fixed upstream: visitors cannot use this as an arbitrary URL proxy.
        headers={k:v for k,v in request.headers.items() if k.lower() not in HOP_HEADERS|{'host','authorization','cookie','forwarded','x-forwarded-for','x-forwarded-host','x-forwarded-proto'}}
        target=request.app.state.client.build_request(request.method,
            '/api/'+path, params=request.query_params, headers=headers, content=request.stream())
        try:response=await request.app.state.client.send(target,stream=True)
        except httpx.RequestError:
            return PlainTextResponse('CycleScope API is unavailable. Start the team launcher on the hosting computer.',status_code=502)
        response_headers={k:v for k,v in response.headers.items() if k.lower() not in HOP_HEADERS}
        if response.headers.get('content-type','').startswith('video/') and 'content-encoding' not in response_headers:
            response_headers['content-encoding']='identity'
        return StreamingResponse(response.aiter_raw(),status_code=response.status_code,
            headers=response_headers,background=BackgroundTask(response.aclose))

    frontend=Path(__file__).resolve().parents[1]/'frontend/dist'
    if not (frontend/'index.html').is_file():raise RuntimeError('Build the frontend first: npm run build --prefix cyclescope/frontend')
    app.mount('/',StaticFiles(directory=frontend,html=True))
    return app
