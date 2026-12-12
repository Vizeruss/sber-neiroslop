import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware import RequestLimits


def build_app(rate_limit=0, max_body_bytes=1000):
    application = FastAPI()
    application.add_middleware(
        RequestLimits,
        path='/ask',
        max_body_bytes=max_body_bytes,
        rate_limit=rate_limit,
    )

    @application.post('/ask')
    def ask():
        return {'ok': True}

    @application.post('/other')
    def other():
        return {'ok': True}

    return application


class LimitTests(unittest.TestCase):
    def test_rejects_oversized_body(self):
        client = TestClient(build_app(max_body_bytes=100))

        response = client.post('/ask', content=b'x' * 200)

        self.assertEqual(response.status_code, 413)

    def test_rejects_requests_over_the_rate(self):
        client = TestClient(build_app(rate_limit=2))

        self.assertEqual(client.post('/ask').status_code, 200)
        self.assertEqual(client.post('/ask').status_code, 200)

        blocked = client.post('/ask')
        self.assertEqual(blocked.status_code, 429)
        self.assertIn('Retry-After', blocked.headers)

    def test_other_paths_are_not_limited(self):
        client = TestClient(build_app(rate_limit=1))

        for _ in range(3):
            self.assertEqual(client.post('/other').status_code, 200)


if __name__ == '__main__':
    unittest.main()
