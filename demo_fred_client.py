"""EXP-V15-002: Historical economic data acquisition."""

import math
from datetime import date

from engine.economic_indicators import list_indicators
from engine.fred_client import FredClient, FredError


def main():
    client = FredClient()

    end = date.today()
    start = date(end.year - 3, 1, 1)

    passed = 0
    total_valid = 0

    print("=" * 72)
    print("BorderWise | EXP-V15-002")
    print("Historical Economic Data Acquisition")
    print(f"Period: {start} to {end}")
    print("=" * 72)

    for indicator in list_indicators():
        print(f"\n{indicator.name} ({indicator.series_id})")

        try:
            metadata = client.get_metadata(
                indicator.series_id
            )

            rows = client.get_observations(
                indicator.series_id,
                start_date=start,
                end_date=end,
            )

            valid = []

            for row in rows:
                try:
                    value = float(row["value"])

                    if math.isfinite(value):
                        valid.append((row["date"], value))

                except (ValueError, TypeError):
                    continue

            if not valid:
                print("  Status: FAIL - No valid observations")
                continue

            valid.sort()

            print("  Status: PASS")
            print("  Frequency:", metadata.get("frequency"))
            print("  Units:", metadata.get("units"))
            print("  Total records:", len(rows))
            print("  Valid records:", len(valid))
            print("  Missing records:", len(rows) - len(valid))
            print("  First observation:", valid[0])
            print("  Latest observation:", valid[-1])
            print("  Minimum:", min(v for _, v in valid))
            print("  Maximum:", max(v for _, v in valid))

            passed += 1
            total_valid += len(valid)

        except FredError as exc:
            print("  Status: FAIL")
            print("  Reason:", str(exc))

    total = len(list_indicators())

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    print(f"Valid historical observations: {total_valid}")
    print(f"Pass rate: {passed / total * 100:.1f}%")
    print("=" * 72)

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
