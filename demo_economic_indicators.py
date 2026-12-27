from engine.economic_indicators import (
    list_indicators,
    get_fx_indicator,
)


def main():
    print("=" * 72)
    print("BorderWise | V15.1.1")
    print("Economic Indicator Registry")
    print("=" * 72)

    for indicator in list_indicators():
        print(f"\n{indicator.name}")
        print(f"  Series:    {indicator.series_id}")
        print(f"  Category:  {indicator.category}")
        print(f"  Frequency: {indicator.frequency}")
        print(f"  Unit:      {indicator.unit}")
        print(f"  Source:    {indicator.source_url}")

    print("\n" + "=" * 72)
    print("SUPPORTED FX CURRENCIES")

    for currency in ("TWD", "JPY", "INR", "KRW"):
        indicator = get_fx_indicator(currency)
        print(f"  {currency}: {indicator.series_id}")

    print(f"\nTotal indicators: {len(list_indicators())}")
    print("=" * 72)


if __name__ == "__main__":
    main()
