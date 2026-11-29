import os
os.environ['DATABASE_URL'] = 'sqlite+pysqlite:///:memory:'
os.environ['SESSION_SECRET'] = 'pytest-local-test-secret'
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.seed import seed


@pytest.fixture(scope='session', autouse=True)
def prepare():
    seed('demo')


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def session_csrf(client):
    return {'x-csrf-token': client.get('/api/session').json()['csrf']}
