import importlib.util
import json
import tempfile
import time
import unittest
from pathlib import Path
from http.client import HTTPConnection
from threading import Thread
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from backend.server import create_server
from backend.access import Access

CFG = dict(DOKO_AUTH_MODE='adfs', DOKO_ADFS_BASE='https://login.example.org/adfs',
           DOKO_ADFS_ISSUER='https://login.example.org/adfs', DOKO_ADFS_CLIENT_ID='test',
           DOKO_ADFS_CLAIM='groups', DOKO_ADFS_ENTITLEMENT='Doko', DOKO_IDM_URL='https://idm.example.org/request')


class ConfigTest(unittest.TestCase):
    def test_fail_closed(self):
        for cfg in [{'DOKO_AUTH_MODE':'adfs'},dict(CFG,DOKO_IDM_URL='http://example.org')]:
            with self.assertRaises(ValueError):
                Access(cfg, 'http://127.0.0.1:4173')


@unittest.skipUnless(importlib.util.find_spec('jwt') and importlib.util.find_spec('cryptography'), 'Install requirements-adfs.txt')
class LoginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key
        cls.key = generate_private_key(public_exponent=65537,key_size=2048)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = create_server(0, Path(tmp.name)/'db', CFG)
        Thread(target=self.s.serve_forever, args=(0.03,),daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def call(self, path, cookie='', method='GET', headers=None):
        c = HTTPConnection(self.s.authority,timeout=3)
        try:
            c.request(method,path,headers={'Cookie':cookie,**(headers or {})})
            r = c.getresponse()
            return r.status,r.headers,r.read().decode()
        finally:
            c.close()

    def login(self, **overrides):
        import jwt
        status,h,_=self.call('/auth/login')
        self.assertEqual(status,303)
        p=parse_qs(urlsplit(h['Location']).query)
        self.assertEqual(p['code_challenge_method'],['S256'])
        claims=dict(nonce=p['nonce'][0],aud='test',iss=CFG['DOKO_ADFS_ISSUER'],sub='alice',
                    groups=['Doko'],iat=int(time.time()),exp=int(time.time())+300)
        claims.update(overrides)
        token=jwt.encode(claims,self.key,algorithm='RS256',headers={'kid':'a'})
        key=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key()))
        with patch('backend.access.read_json',side_effect=[{'id_token':token},{'keys':[dict(key,kid='a')]}]):
            path='/auth/callback?code=demo&state='+p['state'][0]
            binding=h['Set-Cookie'].split(';')[0]
            response=self.call(path,binding,headers={'Sec-Fetch-Site':'cross-site'})
            self.assertEqual(self.call(path,binding)[0],401)
            return response

    def test_no_rights(self):
        self.assertEqual(self.call('/api/workspace')[0],401)
        self.assertIn('Войти через ADFS',self.call('/')[2])
        code,h,page=self.login(groups=['DokoOther'])
        self.assertEqual(code,403)
        self.assertIn(CFG['DOKO_IDM_URL'],page)
        self.assertNotIn('Set-Cookie',h)

    def test_invalid(self):
        for x in [dict(aud='other'),dict(nonce='other'),dict(exp=1),dict(iss='other')]:
            self.assertEqual(self.login(**x)[0],401)

    def test_login_and_logout(self):
        status,h,_=self.login()
        self.assertEqual(status,303)
        sid=h['Set-Cookie'].split(';')[0]
        owner=json.loads(self.call('/api/me',sid)[2])['id']
        self.assertIn(owner,self.call('/',sid)[2])
        self.assertEqual(self.call('/api/workspace',sid)[0],200)
        self.assertEqual(self.call('/api/workspace',sid,'PUT',{'X-Doko-Owner':'other'})[0],403)
        self.assertEqual(self.call('/auth/logout',sid,'POST')[0],303)
        self.assertEqual(self.call('/api/workspace',sid)[0],401)
        self.assertEqual(self.login(groups=[])[0],403)

