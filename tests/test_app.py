import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'test.db'), 'APP_VERSION': 'test-v1'})
    return app.test_client()


def test_dashboard(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'id="total">0' in response.data


def test_create_task(client):
    response = client.post('/tasks', data={'title': 'Prepare report'}, follow_redirects=True)
    assert response.status_code == 200
    assert b'Prepare report' in response.data
    assert b'id="pending">1' in response.data


def test_edit_task(client):
    client.post('/tasks', data={'title': 'Old title'})
    assert client.get('/tasks/1/edit').status_code == 200
    response = client.post('/tasks/1/edit', data={'title': 'New title'}, follow_redirects=True)
    assert b'New title' in response.data
    assert b'Old title' not in response.data


def test_toggle_status(client):
    client.post('/tasks', data={'title': 'Test pipeline'})
    response = client.post('/tasks/1/toggle', follow_redirects=True)
    assert b'id="completed">1' in response.data
    assert b'id="pending">0' in response.data
    response = client.post('/tasks/1/toggle', follow_redirects=True)
    assert b'id="completed">0' in response.data
    assert b'id="pending">1' in response.data


def test_delete_task(client):
    client.post('/tasks', data={'title': 'Remove this task'})
    response = client.post('/tasks/1/delete', follow_redirects=True)
    assert b'Remove this task' not in response.data
    assert b'id="total">0' in response.data


def test_invalid_task(client):
    assert client.post('/tasks', data={'title': '   '}).status_code == 400
    assert client.post('/tasks', data={'title': 'x' * 151}).status_code == 400


def test_missing_task(client):
    assert client.post('/tasks/999/delete').status_code == 404


def test_health(client):
    assert client.get('/health').get_json() == {'status': 'healthy'}


def test_version(client):
    assert client.get('/version').get_json() == {'version': 'test-v1'}
