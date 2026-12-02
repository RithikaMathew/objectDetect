import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from cyclescope.service.access import install


def test_public_requires_password(monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_PUBLIC','1');monkeypatch.delenv('CYCLESCOPE_ACCESS_PASSWORD',raising=False)
    with pytest.raises(RuntimeError):install(FastAPI())


def test_login_protects_media_and_mutations(monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_ACCESS_PASSWORD','example-long-test-password')
    app=FastAPI();install(app)
    @app.get('/api/video')
    def video():return {'ok':True}
    @app.put('/api/edit')
    def edit():return {'ok':True}
    client=TestClient(app)
    assert client.get('/api/video').status_code==401
    assert client.put('/api/edit').status_code==401
    assert client.get('/api/video',headers={'Authorization':'Basic ???'}).status_code==401
    response=client.get('/api/video',auth=('reviewer','example-long-test-password'))
    assert response.status_code==200
    assert response.headers['cache-control']=='private, no-store'
    assert client.put('/api/edit',auth=('reviewer','example-long-test-password')).status_code==200
    assert client.put('/api/edit',auth=('reviewer','example-long-test-password'),headers={'Origin':'https://unrelated.example'}).status_code==403


def test_explicit_shared_password_length(monkeypatch):
    monkeypatch.setenv('CYCLESCOPE_PUBLIC','1')
    monkeypatch.setenv('CYCLESCOPE_ACCESS_PASSWORD','123')
    monkeypatch.setenv('CYCLESCOPE_ACCESS_USER','prof')
    with pytest.raises(RuntimeError):install(FastAPI())
    monkeypatch.setenv('CYCLESCOPE_ACCESS_MIN_LENGTH','3')
    app=FastAPI();install(app)
    @app.get('/')
    def home():return {'ok':True}
    client=TestClient(app)
    assert client.get('/').status_code==401
    assert client.get('/',auth=('prof','123')).status_code==200
    assert client.get('/',auth=('prof','wrong')).status_code==401
