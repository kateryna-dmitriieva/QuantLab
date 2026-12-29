"""PUB-003 synthetic source-availability, revision and split-boundary experiment."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import types
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
UTC = timezone.utc
MINUTE = timedelta(minutes=1)
LATENCY = timedelta(seconds=90)
LABEL_DELAY = timedelta(minutes=3, seconds=30)
DEP_PATHS = {"data_validator.py", "data/calendar.json", "data/manifest.json",
             "data/clean.csv", "data/challenge.csv"}
MODES = ("naive", "causal")
WIDTHS = (1, 3)


class ContractError(ValueError):
    """The input or time contract is invalid; block the study."""


def parse_utc(s: str) -> datetime:
    try:
        dt = datetime.fromisoformat(s)
    except (ValueError, TypeError) as exc:
        raise ContractError(f"Invalid UTC label: {s}") from exc
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0) or stamp(dt) != s:
        raise ContractError(f"Not a canonical UTC label: {s}")
    return dt


def stamp(dt: datetime) -> str:
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise ContractError("Expected aware UTC datetime.")
    return dt.isoformat(timespec="seconds").replace("+00:00", "Z")


def utc_minute(s: str) -> datetime:
    t = parse_utc(s)
    if t.second or t.microsecond:
        raise ContractError("Expected a whole-minute label.")
    return t


def hash_bytes(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob_sha": hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()}


def load_pub002(directory: Path, manifest_file: Path) -> tuple[dict, list, dict]:
    """Use only the five exact previously published synthetic study inputs."""
    try:
        manifest = json.loads(manifest_file.read_bytes())
        if manifest.get("publication") != "PUB-002" or set(manifest["files"]) != DEP_PATHS:
            raise ContractError("Unexpected dependency manifest.")
        raw = {name: (directory / name).read_bytes() for name in sorted(DEP_PATHS)}
        for name, value in raw.items():
            if hash_bytes(value) != manifest["files"][name]:
                raise ContractError(f"PUB-002 dependency mismatch: {name}")
        # Execute precisely the verified, previously authored validator source.
        # This is local trusted project code, not an arbitrary external plugin.
        validator = types.ModuleType("pub002_verified_validator")
        validator.__file__ = str(directory / "data_validator.py")
        sys.modules[validator.__name__] = validator
        exec(compile(raw["data_validator.py"], validator.__file__, "exec"), validator.__dict__)
        cal = json.loads(raw["data/calendar.json"])
        grid = validator.expected_grid(cal)
        source_manifest = json.loads(raw["data/manifest.json"])
        for name in ("calendar.json", "clean.csv", "challenge.csv"):
            h = hash_bytes(raw["data/" + name])
            if h["bytes"] != source_manifest["files"][name]["bytes"] or h["sha256"] != source_manifest["files"][name]["sha256"]:
                raise ContractError("PUB-002 source manifest mismatch.")
        sessions = []
        for interval in cal["intervals"]:
            start, end = utc_minute(interval["start"]), utc_minute(interval["end"])
            sessions.append((interval["instrument"], tuple(start + i * MINUTE for i in range((end-start)//MINUTE))))
        if sum(len(slots) for _, slots in sessions) != len(grid):
            raise ContractError("Session grid mismatch.")
        fixtures = {}
        for name in ("clean", "challenge"):
            inputs = raw[f"data/{name}.csv"]
            result = validator.audit(inputs, grid)
            eligible = {(r["instrument"], r["timestamp_utc"]) for r in result.key_rows if r["status"] == "usable"}
            bars = {}
            for row in validator.parse_csv(inputs):
                if len(row) != 6:
                    continue
                iso, flag = validator.parse_minute(row[1])
                key = row[0], iso
                if flag or key not in eligible:
                    continue
                dt = utc_minute(iso)
                k = row[0], dt
                if k in bars:
                    raise ContractError("Duplicate usable bar.")
                bars[k] = Bar(dt, dt + LATENCY, Decimal(row[5]))
            if len(bars) != len(eligible):
                raise ContractError("Usable bar reconstruction mismatch.")
            fixtures[name] = bars
        return fixtures, sessions, {"verified_count": len(raw), "dependencies": manifest["files"]}
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ContractError("Could not verify or reconstruct PUB-002 inputs.") from exc


@dataclass(frozen=True)
class Bar:
    observed: datetime
    available: datetime
    close: Decimal

    def __post_init__(self):
        stamp(self.observed)
        stamp(self.available)
        if self.available < self.observed or not self.close.is_finite() or self.close <= 0:
            raise ContractError("Invalid bar availability or close.")


@dataclass(frozen=True)
class Feature:
    status: str
    value: str = ""
    sources: tuple[datetime, ...] = ()
    available_times: tuple[datetime, ...] = ()


def feature(symbol: str, slots: tuple[datetime, ...], decision: datetime,
            bars: dict, width: int, mode: str) -> Feature:
    if width not in WIDTHS or mode not in MODES or decision not in slots:
        raise ContractError("Feature contract mismatch.")
    # Eligibility uses the schedule's known publication latency, not whichever
    # source happens to be present; no backward search over missing records.
    ends = [t for t in slots if (t + LATENCY <= decision if mode == "causal" else t <= decision)]
    if len(ends) < width:
        return Feature("insufficient_session_history")
    selected = tuple(ends[-width:])
    if any(b-a != MINUTE for a,b in zip(selected,selected[1:])):
        raise ContractError("Nonconsecutive scheduled feature window.")
    records = [bars.get((symbol,t)) for t in selected]
    if any(r is None for r in records):
        return Feature("required_slot_unusable")
    # Enforce the schedule's exact availability contract on actual source lineage.
    if any(r.observed != t or r.available != t+LATENCY for r,t in zip(records,selected)):
        raise ContractError("Bar lineage differs from declared contract.")
    ts = tuple(r.available for r in records)
    if mode == "causal" and any(t > decision for t in ts):
        raise ContractError("Causal feature contains future information.")
    value = sum((r.close for r in records), Decimal(0))/Decimal(width)
    return Feature("present", format(value,".6f"), selected, ts)


def violation(f: Feature, decision: datetime) -> bool:
    return f.status == "present" and any(t > decision for t in f.available_times)


def bar_experiment(fixtures: dict, sessions: list) -> tuple[list[dict],dict]:
    evaluations = []
    summary = {}
    for fixture,bars in fixtures.items():
        counts = {(mode,width):Counter() for mode in MODES for width in WIDTHS}
        for symbol,slots in sessions:
            for decision in slots:
                prefix = {k:v for k,v in bars.items() if v.available <= decision}
                for mode in MODES:
                    for width in WIDTHS:
                        f = feature(symbol,slots,decision,bars,width,mode)
                        prefix_f = feature(symbol,slots,decision,prefix,width,mode)
                        leak = violation(f,decision)
                        equal = f == prefix_f
                        c=counts[mode,width]
                        c["decisions"]+=1
                        c[f.status]+=1
                        c["violations"]+=int(leak)
                        c["prefix_equal"]+=int(equal)
                        evaluations.append({"fixture":fixture,"instrument":symbol,
                            "decision_utc":stamp(decision),"mode":mode,"window":width,
                            "status":f.status,"value":f.value,
                            "source_labels":"|".join(map(stamp,f.sources)),
                            "source_available":"|".join(map(stamp,f.available_times)),
                            "future_violation":int(leak),"prefix_equal":int(equal)})
        summary[fixture] = {f"{mode}_{width}":{key:counts[mode,width][key] for key in
                            ("decisions","present","insufficient_session_history","required_slot_unusable","violations","prefix_equal")}
                            for mode in MODES for width in WIDTHS}
    return evaluations,summary


@dataclass(frozen=True)
class Event:
    observed: datetime
    available: datetime
    value: int

    def __post_init__(self):
        stamp(self.observed); stamp(self.available)
        if self.available < self.observed:
            raise ContractError("Event publication precedes observation.")


def require_unique(events: list[Event]) -> None:
    if len({(e.observed,e.available) for e in events}) != len(events):
        raise ContractError("Duplicate observation/availability key.")


def select_event(events: list[Event], decision: datetime, causal: bool) -> Event | None:
    stamp(decision)
    require_unique(events)
    eligible = [e for e in events if e.observed <= decision and (not causal or e.available <= decision)]
    return max(eligible,key=lambda e:(e.observed,e.available),default=None)


def read_rows(path: Path, header: tuple[str,...]) -> list[list[str]]:
    with path.open(encoding="utf-8",newline="") as f:
        reader = csv.reader(f,strict=True)
        if tuple(next(reader,())) != header:
            raise ContractError("Unexpected event fixture header.")
        rows = list(reader)
        if not rows or any(len(row)!=len(header) for row in rows):
            raise ContractError("Malformed event fixture.")
        return rows


def revision_experiment(data_dir: Path) -> tuple[list[dict],dict]:
    events=[Event(utc_minute(o),utc_minute(a),int(v)) for o,a,v in read_rows(data_dir/"revision_events.csv",
            ("observation_utc","available_utc","value"))]
    require_unique(events)
    decisions=[utc_minute(r[0]) for r in read_rows(data_dir/"revision_decisions.csv",("decision_utc",))]
    if decisions!=sorted(set(decisions)):
        raise ContractError("Decision times must be sorted and unique.")
    rows=[]
    counts={mode:Counter() for mode in MODES}
    for t in decisions:
        prefix=[e for e in events if e.available<=t]
        for mode in MODES:
            causal=mode=="causal"
            selected=select_event(events,t,causal)
            same=selected==select_event(prefix,t,causal)
            leak=selected is not None and selected.available>t
            c=counts[mode]
            c["decisions"]+=1
            c["present"]+=int(selected is not None)
            c["violations"]+=int(leak)
            c["prefix_equal"]+=int(same)
            rows.append({"decision_utc":stamp(t),"mode":mode,
                         "observation_utc":stamp(selected.observed) if selected else "",
                         "available_utc":stamp(selected.available) if selected else "",
                         "value":selected.value if selected else "",
                         "future_violation":int(leak),"prefix_equal":int(same)})
    return rows,{mode:{k:counts[mode][k] for k in ("decisions","present","violations","prefix_equal")} for mode in MODES}


def allowed_training(decision: datetime, label_available: datetime, cutoff: datetime) -> bool:
    for t in (decision,label_available,cutoff):
        stamp(t)
    if label_available<decision:
        raise ContractError("Label availability precedes decision.")
    return decision<cutoff and label_available<cutoff


def split_experiment() -> tuple[list[dict],dict]:
    start=utc_minute("2022-01-03T09:00:00Z")
    cutoff=start+8*MINUTE
    rows=[]
    for i in range(8):
        decision=start+i*MINUTE
        available=decision+LABEL_DELAY
        rows.append({"decision_utc":stamp(decision),"label_available_utc":stamp(available),
                     "first_evaluation_utc":stamp(cutoff),
                     "admitted":int(allowed_training(decision,available,cutoff))})
    accepted=sum(r["admitted"] for r in rows)
    return rows,{"candidate_training_decisions":len(rows),"admitted":accepted,"purged":len(rows)-accepted}


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=tuple(rows[0]),lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def run(pub002: Path, output: Path, data_dir: Path=HERE/"data") -> dict:
    fixtures,sessions,dep=load_pub002(pub002,data_dir/"dependency_manifest.json")
    bar_rows,bar_summary=bar_experiment(fixtures,sessions)
    rev_rows,rev_summary=revision_experiment(data_dir)
    split_rows,split_summary=split_experiment()
    summary={"bar_experiment":bar_summary,"revision_experiment":rev_summary,"split_guard":split_summary,
             "dependency_integrity":dep,"source_contract":{"bar_availability_seconds_after_label":90,
             "label_availability_seconds_after_decision":210,"data":"synthetic only"}}
    output.mkdir(parents=True,exist_ok=True)
    (output/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    write_csv(output/"bar_decisions.csv",bar_rows)
    write_csv(output/"revision_join.csv",rev_rows)
    write_csv(output/"split_guard.csv",split_rows)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pub002-dir",type=Path,default=HERE.parent/"002-data-quality")
    parser.add_argument("--output-dir",type=Path,default=HERE/"results")
    args=parser.parse_args()
    try:
        summary=run(args.pub002_dir,args.output_dir)
    except (ContractError,ValueError,OSError) as exc:
        parser.exit(2,f"Study blocked: {exc}\n")
    for fixture,results in summary["bar_experiment"].items():
        print(fixture,{k:(v["present"],v["violations"],v["prefix_equal"]) for k,v in results.items()})
    print("revision",summary["revision_experiment"])
    print("split",summary["split_guard"])


if __name__=="__main__":
    main()
