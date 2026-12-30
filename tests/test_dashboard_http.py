import json
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from quantlab.dashboard import Handler

class DashboardHTTPTests(unittest.TestCase):
    def test_web_assets_and_api(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base="http://127.0.0.1:"+str(server.server_port)
        try:
            for path,expected in [("/",b"Trading dashboard"),("/app.js",b"run()"),("/style.css",b".metrics")]:
                with urlopen(base+path,timeout=5) as res:
                    self.assertIn(expected,res.read())
            def post(path,data):
                req=Request(base+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
                with urlopen(req,timeout=5) as res:return json.load(res)
            r=post("/api/backtest",{"source":"demo"})
            self.assertEqual(r["summary"]["paper_fills"],4)
            a=post("/api/paper",{"id":r["id"],"action":"BUY","quantity":1})
            self.assertEqual(a["quantity"],"1.000000")
            with self.assertRaises(HTTPError):
                urlopen(Request(base+"/api/backtest",data=b"{}",headers={"Content-Type":"application/json","Origin":"https://example.com"}))
        finally:server.shutdown();server.server_close();thread.join()
