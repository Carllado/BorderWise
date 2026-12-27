"""EXP-V15-003: Economic observation quality validation."""

from datetime import date

from engine.economic_indicators import list_indicators
from engine.fred_client import FredClient, FredError
from engine.economic_data import (
    normalize_observations,
    EconomicDataError,
)


def main():
    client = FredClient()

    start = date(2023, 1, 1)
    end = date(2026, 12, 26)

    passed = 0
    total_records = 0
    total_valid = 0
    total_missing = 0

    print("=" * 72)
    print("BorderWise | EXP-V15-003")
    print("Economic Data Quality Validation")
    print(f"Period: {start} to {end}")
    print("=" * 72)

    for indicator in list_indicators():
        print(f"\n{indicator.name} ({indicator.series_id})")

        try:
            raw = client.get_observations(
                indicator.series_id,
                start_date=start,
                end_date=end,
            )

            series = normalize_observations(
                indicator.series_id,
                raw,
            )

            if not series.observations:
                raise EconomicDataError(
                    "No valid economic observations."
                )

            assert (
                series.valid_records
                + series.missing_records
                == series.total_records
            )

            assert all(
                start <= row.date <= end
                for row in series.observations
            )

            assert all(
                a.date < b.date
                for a, b in zip(
                    series.observations,
                    series.observations[1:],
                )
            )

            print("  Status: PASS")
            print("  Total:", series.total_records)
            print("  Valid:", series.valid_records)
            print("  Missing:", series.missing_records)
            print(
                f"  Completeness: "
                f"{series.completeness:.2%}"
            )
            print("  First:", series.first)
            print("  Latest:", series.latest)
            print("  Minimum:", series.minimum)
            print("  Maximum:", series.maximum)

            total_records += series.total_records
            total_valid += series.valid_records
            total_missing += series.missing_records

            passed += 1

        except (FredError, EconomicDataError, AssertionError) as exc:
            print("  Status: FAIL")
            print("  Reason:", str(exc))

    total = len(list_indicators())

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print(f"Passed: {passed}/{total}")
    print(f"Total records: {total_records}")
    print(f"Valid observations: {total_valid}")
    print(f"Missing observations: {total_missing}")

    if total_records:
        print(
            f"Overall completeness: "
            f"{total_valid / total_records:.2%}"
        )

    print("=" * 72)

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
