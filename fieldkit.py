# Cyberstorm007 | github.com/Cyberstorm007
"""Seven offline tools for checking operational data."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from graphlib import TopologicalSorter
from pathlib import Path


def number(value):
    n = Decimal(value)
    if not n.is_finite() or n < 0:
        raise ValueError(f"expected a nonnegative finite number, got {value}")
    return n


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("include timezone in timestamps")
    return dt.timestamp()


def tokenscope(rows):
    """Check price feed consistency without connecting to a wallet."""
    groups = defaultdict(list)
    for row in rows:
        key = (row["chain"], row["asset"])
        price = number(row["price"])
        if price == 0:
            raise ValueError("zero price")
        groups[key].append((instant(row["time"]), price))
    result = []
    for (chain, asset), samples in sorted(groups.items()):
        times = [t for t, _ in samples]
        quotes = defaultdict(set)
        for t, price in samples:
            quotes[t].add(price)
        result.append(dict(chain=chain, asset=asset, samples=len(times),
                           repeated=len(times)-len(quotes),
                           conflicts=sum(len(p)>1 for p in quotes.values()),
                           out_of_order=sum(a>b for a,b in zip(times,times[1:])),
                           latest_prices=sorted(map(str,quotes[max(times)]))))
    return result


def coordinator(rows):
    """Compute parallel work batches from a dependency graph."""
    graph = {}
    for row in rows:
        key = row["task"]
        if key in graph:
            raise ValueError(f"duplicate task {key}")
        graph[key] = row["needs"].split()
    unknown = {n for deps in graph.values() for n in deps} - graph.keys()
    if unknown:
        raise ValueError(f"unknown dependencies {sorted(unknown)}")
    sorter = TopologicalSorter(graph)
    sorter.prepare()
    batches = []
    while sorter.is_active():
        batch = sorted(sorter.get_ready())
        batches.append(batch)
        sorter.done(*batch)
    return batches


def contacts(rows):
    """Count duplicate email addresses without printing addresses."""
    seen = Counter()
    invalid = []
    for i, row in enumerate(rows, 1):
        local, _, domain = row["email"].partition("@")
        if (not local or "@" in domain or "." not in domain or
                "" in domain.split(".") or any(c.isspace() for c in row["email"])):
            invalid.append(i)
        else:
            seen[local, domain.lower()] += 1
    return dict(unique=len(seen), duplicate_rows=sum(seen.values())-len(seen),
                invalid_records=invalid)


def ledger(rows):
    """Reconcile debit and credit totals per reference and currency."""
    balances = defaultdict(Decimal)
    for row in rows:
        debit, credit = number(row["debit"]), number(row["credit"])
        if debit and credit:
            raise ValueError("split debit and credit entries")
        balances[row["ref"],row["currency"]] += debit-credit
    return [dict(ref=r, currency=c, difference=str(v))
            for (r,c),v in sorted(balances.items()) if v]


def shifts(rows):
    """Calculate elapsed working time, rejecting overlapping intervals."""
    groups = defaultdict(list)
    for row in rows:
        a,b = instant(row["start"]), instant(row["end"])
        if a >= b:
            raise ValueError("end must be after start")
        groups[row["worker"]].append((a,b))
    totals = {}
    for worker, periods in groups.items():
        periods.sort()
        if any(x[1]>y[0] for x,y in zip(periods,periods[1:])):
            raise ValueError(f"overlap for {worker}")
        totals[worker] = round(sum(b-a for a,b in periods)/3600, 4)
    return totals


def gaps(rows):
    """Report interruptions longer than each device's allowed silence."""
    groups = defaultdict(list)
    limits = {}
    for row in rows:
        device = row["device"]
        limit = number(row["limit_seconds"])
        if not limit or limits.setdefault(device,limit) != limit:
            raise ValueError("use one positive limit per device")
        groups[device].append((instant(row["time"]),row["time"]))
    result = []
    for device, samples in sorted(groups.items()):
        samples.sort()
        for (a,start),(b,end) in zip(samples,samples[1:]):
            if b-a > limits[device]:
                result.append(dict(device=device, start=start, end=end, seconds=b-a))
    return result


def counters(rows):
    """Reconcile cumulative meter readings with explicit reset uncertainty."""
    devices = defaultdict(list)
    for row in rows:
        devices[row["device"]].append((instant(row["time"]), number(row["reading"])))
    report = {}
    for device, samples in sorted(devices.items()):
        samples.sort()
        total, decreases = Decimal(0), 0
        for (t0, a), (t1, b) in zip(samples, samples[1:]):
            if t0 == t1:
                raise ValueError("duplicate device timestamp")
            if b < a:
                decreases += 1
            else:
                total += b - a
        report[device] = dict(samples=len(samples), observed_increase=str(total),
                              decreasing_intervals=decreases,
                              review=bool(decreases or len(samples) < 2))
    return report


TOOLS = {f.__name__: f for f in (tokenscope, coordinator, contacts, ledger, shifts, gaps, counters)}


def run(name, stream):
    data = csv.DictReader(stream, strict=True)
    fields = data.fieldnames
    if not fields or len(set(fields)) != len(fields) or not all(fields):
        raise ValueError("missing or duplicate column names")

    def records():
        for row in data:
            if None in row or None in row.values():
                raise ValueError(f"wrong field count on line {data.line_num}")
            cleaned = {k:v.strip() for k,v in row.items()}
            if any(not v and k != "needs" for k,v in cleaned.items()):
                raise ValueError(f"blank field on line {data.line_num}")
            yield cleaned
    iterator = records()
    from itertools import chain
    first = next(iterator, None)
    if first is None:
        raise ValueError("no records")
    return TOOLS[name](chain([first], iterator))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=TOOLS)
    parser.add_argument("file", help="CSV path or - for stdin")
    args = parser.parse_args()
    try:
        if args.file == "-":
            output = run(args.tool, sys.stdin)
        else:
            with Path(args.file).open(encoding="utf-8-sig", newline="") as stream:
                output = run(args.tool, stream)
        print(json.dumps(output, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
