"""Account deletion authorization and immediate session revocation."""
import unittest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from ref05.auth import install, password_hash
from ref05.db import User, LoginSession


class AdminDeletionTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        User.__table__.create(self.engine)
        LoginSession.__table__.create(self.engine)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        with self.sessions.begin() as db:
            for name, admin in [('admin', 1), ('regular', 0), ('target', 0)]:
                db.add(User(username=name, password_hash=password_hash('test-password'), state='SC', admin=admin, active=1, grants=[]))
        app = FastAPI()
        install(app, self.sessions)
        self.client = TestClient(app)
        self.headers = {'X-Requested-With': 'BuscaFederada'}

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def login(self, name):
        response = self.client.post('/auth/login', json={'username': name, 'password': 'test-password'}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        return response.cookies.get('session')

    def test_deletion_revokes_sessions_and_login(self):
        target_token = self.login('target')
        self.login('admin')
        response = self.client.delete('/admin/users/target', headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.client.cookies.clear()
        self.client.cookies.set('session', target_token)
        self.assertEqual(self.client.get('/auth/me').status_code, 401)
        response = self.client.post('/auth/login', json={'username':'target', 'password':'test-password'}, headers=self.headers)
        self.assertEqual(response.status_code, 401)
        self.login('admin')
        self.assertNotIn('target', [u['username'] for u in self.client.get('/admin/users').json()])

    def test_authorization_and_protected_admin(self):
        self.assertEqual(self.client.delete('/admin/users/target', headers=self.headers).status_code, 401)
        self.login('regular')
        self.assertEqual(self.client.delete('/admin/users/target', headers=self.headers).status_code, 403)
        self.login('admin')
        self.assertEqual(self.client.delete('/admin/users/admin', headers=self.headers).status_code, 403)
        self.assertEqual(self.client.delete('/admin/users/missing', headers=self.headers).status_code, 404)
        self.assertEqual(self.client.delete('/admin/users/target').status_code, 403)
        self.assertEqual(self.client.delete('/admin/users/target', headers={**self.headers, 'Origin':'https://other.example'}).status_code, 403)

    def test_short_password_create_and_login(self):
        self.login('admin')
        response = self.client.put('/admin/users/short', json={'username':'short', 'password':'1', 'state':'SC', 'grants':[]}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        response = self.client.post('/auth/login', json={'username':'short', 'password':'1'}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        response = self.client.post('/auth/login', json={'username':'short', 'password':''}, headers=self.headers)
        self.assertEqual(response.status_code, 422)


class ConsultationPurposeTests(unittest.TestCase):
    def test_purpose_is_derived_from_act(self):
        from ref05.api import Consultation
        for act in ('nascimento', 'casamento', 'obito'):
            body = Consultation(act=act, person={'name':'Ana'})
            self.assertEqual(body.purpose, f'localizar_{act}_sintetico')

    def test_legacy_purpose_validation(self):
        from ref05.api import Consultation
        from pydantic import ValidationError
        body = Consultation(act='nascimento', person={'name':'Ana'}, purpose='localizar_nascimento_sintetico')
        self.assertEqual(body.purpose, 'localizar_nascimento_sintetico')
        with self.assertRaises(ValidationError):
            Consultation(act='nascimento', person={'name':'Ana'}, purpose='outra')

    def test_person_is_required_and_legacy_token_is_rejected(self):
        from ref05.api import Consultation
        from pydantic import ValidationError
        for body in ({'act':'nascimento'}, {'act':'nascimento','token':'SYN-0000'}, {'act':'nascimento','person':{'name':'Ana'},'token':'SYN-0000'}):
            with self.assertRaises(ValidationError):
                Consultation(**body)
