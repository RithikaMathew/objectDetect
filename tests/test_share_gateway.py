import httpx
from fastapi.testclient import TestClient
from cyclescope.service.share_gateway import create_app


def test_shared_review_proxy_auth_edits_and_range(monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_PUBLIC','1');monkeypatch.setenv('CYCLESCOPE_ACCESS_PASSWORD','long-test-password-123')
    seen=[]
    class Bytes(httpx.AsyncByteStream):
        def __init__(self,data):self.data=data
        async def __aiter__(self):yield self.data
    async def upstream(request):
        seen.append((request.method,str(request.url),dict(request.headers),await request.aread()))
        if request.url.path.endswith('/video'):
            return httpx.Response(206,headers={'content-range':'bytes 0-3/100','content-length':'4'},stream=Bytes(b'mp4!'))
        return httpx.Response(200,headers={'content-type':'application/json'},stream=Bytes(b'{"saved":true}'))
    with TestClient(create_app(httpx.MockTransport(upstream))) as client:
        assert client.get('/').status_code==401
        assert client.patch('/api/jobs/test/tracks/1',json={'cls':'car'}).status_code==401
        auth=('reviewer','long-test-password-123')
        assert client.get('/',auth=auth).status_code==200
        response=client.patch('/api/jobs/test/tracks/1?compact=true',auth=auth,json={'cls':'car'})
        assert response.json()=={'saved':True}
        assert seen[-1][0]=='PATCH' and seen[-1][1].endswith('?compact=true')
        assert seen[-1][3]==b'{"cls":"car"}'
        assert 'authorization' not in seen[-1][2]
        response=client.get('/api/jobs/test/video',auth=auth,headers={'Range':'bytes=0-3'})
        assert response.status_code==206 and response.content==b'mp4!'
        assert response.headers['content-range']=='bytes 0-3/100'
        assert seen[-1][2]['range']=='bytes=0-3'
        assert client.delete('/api/jobs/test',auth=auth,headers={'Origin':'https://other.example'}).status_code==403


def test_explicit_anonymous_sharing_allows_edits(monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_PUBLIC','1')
    monkeypatch.setenv('CYCLESCOPE_SHARE_ANONYMOUS','1')
    seen=[]
    class Empty(httpx.AsyncByteStream):
        async def __aiter__(self):
            if False:yield b''
    async def upstream(request):
        seen.append(request.method)
        return httpx.Response(204,stream=Empty())
    with TestClient(create_app(httpx.MockTransport(upstream))) as client:
        assert client.get('/').status_code==200
        assert client.patch('/api/jobs/test/tracks/1',json={'cls':'car'}).status_code==204
        assert client.delete('/api/jobs/test').status_code==204
        assert seen==['PATCH','DELETE']
        assert client.patch('/api/jobs/test/tracks/1',json={},headers={'Origin':'https://other.example'}).status_code==403
