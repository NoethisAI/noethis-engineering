import http.client
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from example import handler_for, init, seed

class HttpTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        db=Path(directory.name)/"example.sqlite"
        init(db);seed(db)
        self.server=ThreadingHTTPServer(("127.0.0.1",0),handler_for(db))
        thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(lambda:(self.server.shutdown(),thread.join(2),self.server.server_close()))
    def request(self, method, path, body=None, headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_address[1],timeout=3)
        try:
            conn.request(method,path,body,headers or {})
            r=conn.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:conn.close()
    def test_live_health_and_csp(self):
        status,headers,raw=self.request("GET","/")
        self.assertEqual(status,200)
        self.assertIn("default-src 'none'",headers["Content-Security-Policy"])
        self.assertIn(b"Independent",raw)
        self.assertEqual(self.request("GET","/health")[0],200)
    def test_live_scope_and_read(self):
        status,_,raw=self.request("GET","/api/readings?asset=N-101",headers={"X-Example-Scope":"north"})
        self.assertEqual(status,200)
        self.assertEqual(len(json.loads(raw)["readings"]),3)
        self.assertEqual(self.request("GET","/api/readings?asset=N-101",headers={"X-Example-Scope":"south"})[0],403)
    def test_live_post_reject_and_duplicate(self):
        row={"asset":"N-101","observed_at":"2026-01-01T12:00:00Z","unit":"degC","value":23}
        hdr={"X-Example-Scope":"north","Content-Type":"application/json"}
        self.assertEqual(self.request("POST","/api/readings",json.dumps(row),hdr)[0],201)
        self.assertEqual(self.request("POST","/api/readings",json.dumps(row),hdr)[0],409)
        self.assertEqual(self.request("POST","/api/readings",b"x"*4097,hdr)[0],413)
    def test_no_directory_serving(self):
        for n in ["/example.py","/../example.py","/tests/test_http.py"]:
            self.assertEqual(self.request("GET",n)[0],404)
