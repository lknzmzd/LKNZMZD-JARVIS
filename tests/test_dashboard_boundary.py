import pytest
from flask import Flask
from jarvis.web.dashboard_boundary import install_boundary


@pytest.fixture
def client():
    app = Flask(__name__)
    app.add_url_rule('/', 'home', lambda: 'shell')
    app.add_url_rule('/api/auth/login', 'api_auth_login', lambda: 'login', methods=['POST'])
    app.add_url_rule('/api/auth/session', 'api_auth_session', lambda: 'session')
    app.add_url_rule('/api/legacy', 'legacy', lambda: 'secret', methods=['GET', 'POST'])
    app.add_url_rule('/api/personal/tasks', 'api_personal_tasks', lambda: 'tasks')
    app.add_url_rule('/api/spotify/callback', 'api_spotify_callback', lambda: 'callback')
    app.add_url_rule('/ws/monitor', 'ws', lambda: 'private')
    install_boundary(app, lambda token: {'name':'test', 'role':token} if token in ('owner','admin','guest') else None)
    return app.test_client()


@pytest.mark.parametrize('method', ['get','post'])
def test_legacy_requires_owner(client, method):
    call = getattr(client, method)
    assert call('/api/legacy').status_code == 401
    assert call('/api/legacy', headers={'X-Operator-Token':'invalid'}).status_code == 401
    assert call('/api/legacy', headers={'X-Operator-Token':'guest'}).status_code == 403
    assert call('/api/legacy', headers={'X-Operator-Token':'owner'}).status_code == 200
    assert call('/api/legacy', headers={'X-Operator-Token':'admin'}).status_code == 200


@pytest.mark.parametrize('host', ['evil.example', '127.0.0.1.evil.example', 'localhost@evil.example'])
def test_host(client, host):
    assert client.get('/', headers={'Host':host}).status_code == 403


def test_remote_and_origin(client):
    assert client.get('/', environ_overrides={'REMOTE_ADDR':'192.0.2.1'}).status_code == 403
    assert client.get('/api/legacy', headers={'Origin':'http://evil.example','X-Operator-Token':'owner'}).status_code == 403
    assert client.get('/api/legacy', headers={'Origin':'null','X-Operator-Token':'owner'}).status_code == 403
    assert client.get('/api/legacy', headers={'Sec-Fetch-Site':'cross-site','X-Operator-Token':'owner'}).status_code == 403
    assert client.get('/api/legacy', headers={'Origin':'http://localhost','X-Operator-Token':'owner'}).status_code == 200


def test_login_session_and_websocket(client):
    assert client.get('/').status_code == 200
    assert client.post('/api/auth/login', data={'name':'test'}).status_code == 415
    assert client.post('/api/auth/login', json={'name':'test'}).status_code == 200
    assert client.post('/api/auth/login', json={}, headers={'Origin':'https://evil.example'}).status_code == 403
    assert client.get('/api/auth/session', headers={'X-Operator-Token':'guest'}).status_code == 200
    assert client.get('/api/personal/tasks', headers={'X-Operator-Token':'guest'}).status_code == 200
    assert client.get('/ws/monitor', headers={'X-Operator-Token':'owner'}).status_code == 403
    assert client.get('/api/spotify/callback', headers={'X-Operator-Token':'owner'}).status_code == 403


def test_headers(client):
    response = client.get('/api/legacy')
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
