# FieldKit CLI

Seven offline CSV tools for people who work with operational exports. Run one command at a time. Each returns JSON on standard output and leaves the input unchanged.

## First run

Use Python 3.11 or later in the project folder. No package installation, account or API key is required.

```sh
python3 fieldkit.py coordinator examples/coordinator.csv
python3 fieldkit.py gaps examples/gaps.csv
cat examples/ledger.csv | python3 fieldkit.py ledger -
```

The coordinator groups independent tasks together. In the example, collect and lint can run together, check follows collect, and publish waits for both check and lint.

| Command and input | Result | Interpretation |
| --- | --- | --- |
| [coordinator](examples/coordinator.csv) | [Batches](examples/coordinator.json) | Space-separated task dependencies. Empty needs means ready. No tasks are executed. |
| [tokenscope](examples/tokenscope.csv) | [Feed audit](examples/tokenscope.json) | Counts repeated timestamps, conflicting prices and backwards steps per chain and asset. No trades or network calls. |
| [contacts](examples/contacts.csv) | [Counts](examples/contacts.json) | Basic syntax screening and duplicate counts. Domain comparison ignores case. Invalid records are numbered from 1. No delivery checks or email sending. |
| [ledger](examples/ledger.csv) | [Differences](examples/ledger.json) | Debit minus credit per reference and currency. Balanced groups disappear. Use ordinary decimal amounts within 28 digits of precision including totals. |
| [shifts](examples/shifts.csv) | [Hours](examples/shifts.json) | Elapsed hours by worker rounded to four decimals. Rejects overlapping intervals. |
| [gaps](examples/gaps.csv) | [Interruptions](examples/gaps.json) | Adjacent readings farther apart than the device limit. Cannot detect outages beyond the sample window. |

Match the example headers. Use UTF-8 comma-separated files, ISO 8601 timestamps with timezone offsets, and nonnegative decimal amounts. Use one price unit per asset and a positive limit per device. Blank fields other than needs are rejected. Invalid input exits with code 2. Valid data with findings exits with code 0. Use modest files as some tools keep all samples in memory.

Run `python3 -m unittest -v` before contributing. See [contributing](CONTRIBUTING.md). MIT license.


## Cumulative meter readings

Run `python3 fieldkit.py counters examples/counters.csv`. The command groups by device, sorts by time and sums nonnegative differences. It flags decreases and skips these intervals because the reset time or rollover limit is unknown. Devices with one observation require review. Duplicate timestamps for a device are rejected. The observed increase is not a billing total.
