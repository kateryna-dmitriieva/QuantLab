"""Predefined synthetic oracles and temporal edge tests."""
import json
import os
import shutil
import tempfile
import unittest
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from temporal_study import (HERE, LATENCY, MINUTE, Bar, ContractError, Event,
    allowed_training, bar_experiment, feature, load_pub002, parse_utc,
    revision_experiment, run, select_event, split_experiment, utc_minute)

PUB002=Path(os.environ.get("PUB003_PUB002_DIR",HERE.parent/"002-data-quality"))
DATA=HERE/"data"
def tm(clock): return utc_minute("2022-01-03T"+clock+":00Z")


class StudyOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures,cls.sessions,cls.dep=load_pub002(PUB002,DATA/"dependency_manifest.json")
        cls.rows,cls.bars=bar_experiment(cls.fixtures,cls.sessions)
        cls.revisions,cls.rev=revision_experiment(DATA)
        cls.split_rows,cls.split=split_experiment()

    def test_dependency_count(self):
        self.assertEqual(self.dep["verified_count"],5)
        self.assertEqual({k:len(v) for k,v in self.fixtures.items()},{"clean":240,"challenge":224})

    def test_exact_bar_oracle(self):
        expected={"clean":{"naive_1":(240,240),"causal_1":(232,0),"naive_3":(232,232),"causal_3":(224,0)},
                  "challenge":{"naive_1":(224,224),"causal_1":(216,0),"naive_3":(188,188),"causal_3":(180,0)}}
        for fixture,modes in expected.items():
            for mode,pair in modes.items():
                with self.subTest(fixture=fixture,mode=mode):
                    v=self.bars[fixture][mode]
                    self.assertEqual((v["present"],v["violations"]),pair)
                    self.assertEqual(v["decisions"],240)

    def test_partition(self):
        for modes in self.bars.values():
            for v in modes.values():
                self.assertEqual(v["decisions"],v["present"]+v["insufficient_session_history"]+v["required_slot_unusable"])

    def test_all_causal_prefixes(self):
        causal=[r for r in self.rows if r["mode"]=="causal"]
        self.assertEqual(len(causal),960)
        self.assertEqual(sum(r["prefix_equal"] for r in causal),960)

    def test_naive_prefix_changes_if_present(self):
        naive=[r for r in self.rows if r["mode"]=="naive"]
        self.assertEqual(len(naive),960)
        self.assertTrue(all(r["prefix_equal"]==int(r["status"]!="present") for r in naive))

    def test_causal_lineage_no_future(self):
        for r in self.rows:
            if r["mode"]=="causal" and r["status"]=="present":
                self.assertTrue(all(parse_utc(t)<=parse_utc(r["decision_utc"]) for t in r["source_available"].split("|")))

    def test_naive_lineage_every_present_leaks(self):
        for r in self.rows:
            if r["mode"]=="naive" and r["status"]=="present":
                self.assertEqual(r["future_violation"],1)

    def test_session_reset(self):
        for symbol,slots in self.sessions:
            for width in (1,3):
                n=width+1
                for t in slots[:n]:
                    self.assertEqual(feature(symbol,slots,t,self.fixtures["clean"],width,"causal").status,
                                     "insufficient_session_history")
                self.assertEqual(feature(symbol,slots,slots[n],self.fixtures["clean"],width,"causal").status,"present")

    def test_missing_strict_latest(self):
        slots=next(s for sym,s in self.sessions if sym=="SYN_A" and s[0]==tm("09:00"))
        self.assertEqual(feature("SYN_A",slots,tm("09:07"),self.fixtures["challenge"],1,"causal").status,"required_slot_unusable")

    def test_missing_strict_rolling(self):
        slots=next(s for sym,s in self.sessions if sym=="SYN_A" and s[0]==tm("09:00"))
        self.assertEqual(feature("SYN_A",slots,tm("09:09"),self.fixtures["challenge"],3,"causal").status,"required_slot_unusable")
        self.assertEqual(feature("SYN_A",slots,tm("09:11"),self.fixtures["challenge"],3,"causal").status,"present")

    def test_exact_revision_oracle(self):
        self.assertEqual([r["value"] for r in self.revisions if r["mode"]=="causal"],
                         ["",100,100,105,105,105,106,110,110,110,115])

    def test_revision_counts(self):
        self.assertEqual(self.rev,{"naive":{"decisions":11,"present":11,"violations":8,"prefix_equal":3},
                                   "causal":{"decisions":11,"present":10,"violations":0,"prefix_equal":11}})

    def test_exact_split_oracle(self):
        self.assertEqual(self.split,{"candidate_training_decisions":8,"admitted":5,"purged":3})
        self.assertEqual([r["admitted"] for r in self.split_rows],[1,1,1,1,1,0,0,0])

    def test_results_reproduce_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            run(PUB002,a);run(PUB002,b)
            self.assertEqual({f.name:f.read_bytes() for f in a.iterdir()},
                             {f.name:f.read_bytes() for f in b.iterdir()})
            self.assertEqual(len(list(a.iterdir())),4)


class EdgeTests(unittest.TestCase):
    def test_naive_utc_rejected(self):
        with self.assertRaises(ContractError): parse_utc("2022-01-03T09:00:00")

    def test_noncanonical_offset_rejected(self):
        with self.assertRaises(ContractError): parse_utc("2022-01-03T10:00:00+01:00")

    def test_off_grid_minute_rejected(self):
        with self.assertRaises(ContractError): utc_minute("2022-01-03T09:00:30Z")

    def test_bad_bar_availability(self):
        with self.assertRaises(ContractError): Bar(tm("09:00"),tm("08:59"),Decimal("1"))

    def test_bad_close_rejected(self):
        with self.assertRaises(ContractError): Bar(tm("09:00"),tm("09:02"),Decimal("NaN"))

    def test_nonconsecutive_rolling_window(self):
        slots=tuple(tm(t) for t in ("09:00","09:02","09:04"))
        with self.assertRaises(ContractError): feature("SYN_A",slots,slots[-1],{},3,"naive")

    def test_wrong_width_rejected(self):
        with self.assertRaises(ContractError): feature("SYN_A",(tm("09:00"),),tm("09:00"),{},2,"causal")

    def test_lineage_contract_rejected(self):
        slots=tuple(tm(t) for t in ("09:00","09:01","09:02"))
        bad={("SYN_A",slots[0]):Bar(slots[0],slots[0]+MINUTE,Decimal("10"))}
        with self.assertRaises(ContractError): feature("SYN_A",slots,slots[-1],bad,1,"causal")

    def test_mean_arithmetic(self):
        slots=tuple(tm("09:0"+str(i)) for i in range(5))
        bars={("SYN_A",t):Bar(t,t+LATENCY,Decimal(str(i+1))) for i,t in enumerate(slots)}
        f=feature("SYN_A",slots,slots[4],bars,3,"causal")
        self.assertEqual(f.value,"2.000000")
        self.assertEqual(f.sources,slots[:3])

    def test_event_publication_before_observation(self):
        with self.assertRaises(ContractError): Event(tm("09:01"),tm("09:00"),1)

    def test_duplicate_revision_keys(self):
        events=[Event(tm("09:00"),tm("09:02"),1),Event(tm("09:00"),tm("09:02"),2)]
        with self.assertRaises(ContractError): select_event(events,tm("09:03"),True)

    def test_future_revision_not_selected(self):
        events=[Event(tm("09:00"),tm("09:01"),1),Event(tm("09:00"),tm("09:05"),2)]
        self.assertEqual(select_event(events,tm("09:02"),True).value,1)
        self.assertEqual(select_event(events,tm("09:02"),False).value,2)

    def test_inclusive_availability_tie(self):
        e=Event(tm("09:00"),tm("09:02"),1)
        self.assertEqual(select_event([e],tm("09:02"),True),e)

    def test_late_old_event_does_not_displace_newer(self):
        events=[Event(tm("09:00"),tm("09:05"),1),Event(tm("09:03"),tm("09:04"),2)]
        self.assertEqual(select_event(events,tm("09:05"),True).value,2)

    def test_revision_order_invariance(self):
        events=[Event(tm("09:00"),tm("09:02"),1),Event(tm("09:00"),tm("09:03"),2)]
        self.assertEqual(select_event(events,tm("09:04"),True),select_event(events[::-1],tm("09:04"),True))

    def test_before_any_event_none(self):
        self.assertIsNone(select_event([Event(tm("09:00"),tm("09:02"),1)],tm("09:00"),True))

    def test_label_available_exactly_at_cutoff_purged(self):
        self.assertFalse(allowed_training(tm("09:05"),tm("09:08"),tm("09:08")))

    def test_label_before_cutoff_admitted(self):
        self.assertTrue(allowed_training(tm("09:04"),tm("09:07"),tm("09:08")))

    def test_decision_at_cutoff_purged(self):
        self.assertFalse(allowed_training(tm("09:08"),tm("09:08"),tm("09:08")))

    def test_label_before_decision_rejected(self):
        with self.assertRaises(ContractError): allowed_training(tm("09:05"),tm("09:04"),tm("09:08"))

    def test_pinned_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"dep"
            p.mkdir()
            manifest=json.loads((DATA/"dependency_manifest.json").read_text())
            for n in manifest["files"]:
                target=p/n;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(PUB002/n,target)
            f=p/"data/clean.csv"
            f.write_bytes(f.read_bytes()+b"\n")
            with self.assertRaisesRegex(ContractError,"dependency mismatch"):
                run(p,Path(d)/"out")
            self.assertFalse((Path(d)/"out").exists())


if __name__=="__main__":
    unittest.main(verbosity=2)
