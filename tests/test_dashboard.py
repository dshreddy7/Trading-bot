import unittest
from decimal import Decimal
from unittest.mock import patch
from quantlab.dashboard import new_run,paper,analyze
from quantlab.market import history,asset_catalog,parse_csv

class DashboardTests(unittest.TestCase):
    def test_demo(self):
        r=new_run({})
        self.assertEqual(r["symbol"],"DEMO")
        self.assertEqual(len(r["equity"]),30)
        self.assertIn("Synthetic",r["source"])
        self.assertEqual(r["summary"]["paper_fills"],4)
    def test_strategies(self):
        for strategy in ("momentum","reversion"):
            r=new_run({"strategy":strategy})
            self.assertEqual(r["strategy"],strategy)
    def test_csv(self):
        r=new_run({"source":"csv","symbol":"TEST","csv":"Date,Open,Close\n2024-01-02,10,11\n2024-01-03,12,13"})
        self.assertEqual(r["price"][-1]["price"],Decimal("13"))
        self.assertIn("not independently verified",r["source"])
    def test_invalid_csv(self):
        with self.assertRaises(ValueError): parse_csv("a,b\n1,2")
        with self.assertRaises(ValueError): new_run({"source":"csv","symbol":"TEST","csv":"date,open,close\n2024-01-02,1,1\n2024-01-02,1,1"})
    def test_paper_orders_and_reset(self):
        r=new_run({}); id=r["id"]
        a=paper({"id":id,"action":"BUY","quantity":"1"})
        self.assertEqual(a["quantity"],1)
        self.assertLess(a["cash"],10000)
        with self.assertRaises(ValueError): paper({"id":id,"action":"SELL","quantity":"2"})
        with self.assertRaises(ValueError): paper({"id":id,"action":"BUY","quantity":"100000"})
        a=paper({"id":id,"action":"SELL","quantity":"1"})
        self.assertEqual(a["quantity"],0)
        self.assertLess(a["equity"],10000)
        self.assertEqual(paper({"id":id,"action":"reset"})["cash"],10000)
    @patch.dict("os.environ",{"APCA_API_KEY_ID":"test","APCA_API_SECRET_KEY":"test","ALPACA_FEED":"iex"})
    @patch("quantlab.market.request_json")
    def test_real_data_pagination(self,m):
        m.side_effect=[{"bars":{"AAPL":[{"t":"2024-01-02T05:00:00Z","o":100,"c":101}]},"next_page_token":"p2"},{"bars":{"AAPL":[{"t":"2024-01-03T05:00:00Z","o":101,"c":102}]},"next_page_token":None}]
        bars,source=history("AAPL","2024-01-01","2024-01-05")
        self.assertEqual(len(bars),2);self.assertIn("Alpaca",source)
        self.assertIn("page_token=p2",m.call_args.args[0])
    @patch.dict("os.environ",{"APCA_API_KEY_ID":"test","APCA_API_SECRET_KEY":"test"})
    @patch("quantlab.market.request_json")
    def test_catalog(self,m):
        m.return_value=[{"symbol":"AAPL","name":"Apple","status":"active","exchange":"NASDAQ"},{"symbol":"OLD","status":"inactive"}]
        self.assertEqual(asset_catalog()[0]["symbol"],"AAPL");self.assertEqual(len(asset_catalog()),1)
    @patch.dict("os.environ",{"OPENAI_API_KEY":""})
    def test_local_analysis(self):
        self.assertEqual(analyze({"id":new_run({})["id"]})["mode"],"local")
    @patch.dict("os.environ",{"OPENAI_API_KEY":"test"})
    @patch("quantlab.dashboard.request_json")
    def test_ai_analysis(self,m):
        m.return_value={"output":[{"type":"message","content":[{"type":"output_text","text":"Review"}]}]}
        self.assertEqual(analyze({"id":new_run({})["id"]}),{"mode":"ai","text":"Review"})
        self.assertFalse(m.call_args.args[2]["store"])

if __name__=="__main__": unittest.main()
