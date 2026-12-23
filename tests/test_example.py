import json
import tempfile
import unittest
from pathlib import Path
from example import init, seed, dispatch, list_rows, summary
from evaluation import evaluate

class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/"example.sqlite"
        init(self.db);seed(self.db)
    def post(self, entry, scope="north"):
        return dispatch(self.db,"POST","/api/readings",scope,json.dumps(entry).encode(),"application/json")
    def row(self, **changes):
        return {"asset":"N-101","observed_at":"2026-01-01T12:00:00Z","unit":"degC","value":24,**changes}
    def test_health(self):
        self.assertEqual(dispatch(self.db,"GET","/health")[0],200)
    def test_read_order_and_summary(self):
        out=dispatch(self.db,"GET","/api/readings?asset=N-101","north")
        self.assertEqual(out[0],200)
        self.assertEqual(len(out[1]["readings"]),3)
        self.assertEqual(out[1]["readings"][0]["observed_at"],"2026-01-01T08:00:00Z")
        s=dispatch(self.db,"GET","/api/summary?asset=N-101","north")[1]
        self.assertEqual((s["count"],s["min"],s["max"],s["mean"]),(3,25.1,27.2,26.233))
    def test_scope_denial(self):
        for scope in ["","south","unknown"]:
            self.assertEqual(dispatch(self.db,"GET","/api/readings?asset=N-101",scope)[0],403)
        self.assertEqual(self.post(self.row(asset="S-201"))[0],403)
    def test_valid_write_and_restart(self):
        self.assertEqual(self.post(self.row())[0],201)
        init(self.db)
        self.assertEqual(len(list_rows(self.db,"north","N-101")),4)
    def test_duplicate_is_atomic(self):
        self.assertEqual(self.post(self.row())[0],201)
        self.assertEqual(self.post(self.row(value=99))[0],409)
        rows=list_rows(self.db,"north","N-101")
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[-1]["value"],24)
    def test_invalid_fields(self):
        for entry in [self.row(unit="fahrenheit"),self.row(value=True),self.row(value=999),self.row(value=float("nan")),
                      self.row(observed_at="2026-02-31T12:00:00Z"),self.row(new=1),{"asset":"N-101"}]:
            self.assertEqual(self.post(entry)[0],400)
        self.assertEqual(len(list_rows(self.db,"north","N-101")),3)
    def test_malformed_json_and_bounds(self):
        for raw in [b'{',b'{"asset":"N-101","asset":"N-101"}']:
            self.assertEqual(dispatch(self.db,"POST","/api/readings","north",raw,"application/json")[0],400)
        self.assertEqual(dispatch(self.db,"POST","/api/readings","north",b"x"*4097,"application/json")[0],413)
        self.assertEqual(dispatch(self.db,"POST","/api/readings","north",b"{}","text/plain")[0],415)
    def test_invalid_routes_and_queries(self):
        for q in ["","?asset=N-101&asset=S-201","?asset=N-101&extra=1"]:
            self.assertEqual(dispatch(self.db,"GET","/api/readings"+q,"north")[0],400)
        self.assertEqual(dispatch(self.db,"GET","/missing","north")[0],404)
        self.assertEqual(dispatch(self.db,"DELETE","/api/readings","north")[0],405)
    def test_empty_summary(self):
        self.assertEqual(summary([])["mean"],None)
    def test_constructed_evaluation(self):
        result=evaluate()
        self.assertEqual((result["train_count"],result["test_count"]),(24,8))
        self.assertLess(result["linear_trend_mae"],result["constant_last_train_mae"])

if __name__=="__main__":
    unittest.main()
