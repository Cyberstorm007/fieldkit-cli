# Cyberstorm007 | github.com/Cyberstorm007
import io
import unittest
from pathlib import Path

from fieldkit import run


def example(name):
    with Path(f"examples/{name}.csv").open() as stream:
        return run(name, stream)


class Tools(unittest.TestCase):
    def test_batches(self):
        self.assertEqual(example("coordinator"), [["collect", "lint"], ["check"], ["publish"]])

    def test_conflicts(self):
        item = example("tokenscope")[0]
        self.assertEqual((item["conflicts"], item["out_of_order"], item["latest_prices"]), (1, 1, ["2", "3"]))

    def test_contacts(self):
        self.assertEqual(example("contacts"), dict(unique=1, duplicate_rows=1, invalid_records=[3]))

    def test_overnight(self):
        self.assertEqual(example("shifts"), {"A": 8})

    def test_gap(self):
        self.assertEqual(example("gaps")[0]["seconds"], 180)

    def test_money(self):
        self.assertEqual(example("ledger"), [dict(ref="A", currency="INR", difference="0.10")])

    def test_currency_separation(self):
        rows = "ref,currency,debit,credit\na,INR,1,0\na,USD,0,1"
        self.assertEqual(len(run("ledger", io.StringIO(rows))), 2)

    def test_boundary(self):
        rows = "device,time,limit_seconds\nA,2026-01-01T01:00Z,60\nA,2026-01-01T01:01Z,60"
        self.assertEqual(run("gaps", io.StringIO(rows)), [])

    def test_invalid_inputs(self):
        for name, data in [
            ("coordinator", "task,needs\na,b\nb,a"),
            ("coordinator", "task,needs\na,b"),
            ("coordinator", "task,needs\na,\na,"),
            ("contacts", "email,email\na,b"),
            ("contacts", "email\na,b"),
            ("contacts", "email\n"),
            ("ledger", "ref,currency,debit,credit\na,X,NaN,0"),
            ("ledger", "ref,currency,debit,credit\na,X,1,1"),
            ("tokenscope", "chain,asset,time,price\nx,y,2026-01-01T00:00Z,0"),
            ("gaps", "device,time,limit_seconds\na,2026-01-01T00:00,60"),
            ("shifts", "worker,start,end\na,2026-01-01T01:00Z,2026-01-01T03:00Z\na,2026-01-01T02:00Z,2026-01-01T04:00Z")
        ]:
            with self.subTest(name=name, data=data), self.assertRaises(ValueError):
                run(name, io.StringIO(data))


class AdditionalCoverage(unittest.TestCase):
    def test_counter(self):
        self.assertEqual(example("counters")["meter1"], dict(samples=4, observed_increase="7",
                         decreasing_intervals=1, review=True))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            run("counters", io.StringIO("device,time,reading\n" + "A,2026-01-01T00:00Z,1\n"*2))
