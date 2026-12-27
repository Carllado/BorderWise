"""Market data quality and provenance dashboard."""

import pandas as pd
import streamlit as st

from engine.economic_indicators import get_indicator


def build_quality_frame(snapshot):
    records = []

    for item in snapshot.indicators:
        definition = get_indicator(item.series_id)

        valid = item.valid_records
        missing = item.missing_records
        total = valid + missing

        completeness = (
            valid / total * 100
            if total else None
        )

        fetched = getattr(item, "fetched_at", None)
        cache_age = getattr(
            item, "cache_age_seconds", None
        )

        records.append({
            "Indicator": item.series_id,
            "Name": item.name,
            "Available": item.available,
            "Source": item.source or "Unavailable",
            "Frequency": definition.frequency,
            "Unit": definition.unit,
            "Latest observation": (
                str(item.latest_date)
                if item.latest_date else "Unavailable"
            ),
            "Retrieved at": (
                fetched.isoformat()
                if fetched else "Unavailable"
            ),
            "Observation age (days)": getattr(
                item, "observation_age_days", None
            ),
            "Cache age (hours)": (
                cache_age / 3600
                if cache_age is not None else None
            ),
            "Valid records": valid,
            "Missing records": missing,
            "Completeness (%)": completeness,
            "Warnings": " | ".join(
                getattr(item, "warnings", ())
            ),
            "Original source": definition.source_url,
        })

    return pd.DataFrame(records)


def quality_summary(frame):
    valid = int(frame["Valid records"].sum())
    missing = int(frame["Missing records"].sum())
    total = valid + missing

    return {
        "indicators": len(frame),
        "available": int(frame["Available"].sum()),
        "stale": int(
            (frame["Source"] == "stale_cache").sum()
        ),
        "valid": valid,
        "missing": missing,
        "total": total,
        "completeness_pct": (
            valid / total * 100
            if total else None
        ),
    }


def render_market_data_quality(snapshot):
    st.subheader("Data provenance")

    if not snapshot.indicators:
        st.info("No indicator metadata is available.")
        return

    frame = build_quality_frame(snapshot)
    summary = quality_summary(frame)

    columns = st.columns(4)

    columns[0].metric(
        "Indicator coverage",
        f"{summary['available']}/{summary['indicators']}",
    )

    columns[1].metric(
        "Valid observations",
        f"{summary['valid']:,}",
    )

    columns[2].metric(
        "Missing observations",
        f"{summary['missing']:,}",
    )

    completeness = summary["completeness_pct"]

    columns[3].metric(
        "Record completeness",
        (
            f"{completeness:.2f}%"
            if completeness is not None
            else "Unavailable"
        ),
    )

    if summary["stale"]:
        st.warning(
            f"{summary['stale']} indicators use older "
            "cached data."
        )

    if summary["available"] < summary["indicators"]:
        st.warning(
            "Some indicators are unavailable. "
            "Completeness describes returned records "
            "and does not imply complete indicator coverage."
        )

    st.caption(
        "Completeness = valid records divided by all "
        "returned records. It is not calendar-day coverage "
        "or a guarantee of data accuracy."
    )

    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        column_config={
            "Completeness (%)": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Cache age (hours)": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Original source": st.column_config.LinkColumn(
                "Original source"
            ),
        },
    )

    st.download_button(
        "Download data quality report",
        data=frame.to_csv(index=False),
        file_name="borderwise_market_data_quality.csv",
        mime="text/csv",
        key="market_data_quality_csv",
    )

    st.subheader("Indicator diagnostics")

    for item in snapshot.indicators:
        with st.expander(
            f"{item.series_id} | {item.name}"
        ):
            st.write(
                "Availability: "
                + ("Available" if item.available
                   else "Unavailable")
            )

            st.write(
                f"Retrieval source: "
                f"{item.source or 'Unavailable'}"
            )

            st.write(
                f"Latest observation: "
                f"{item.latest_date or 'Unavailable'}"
            )

            warnings = getattr(item, "warnings", ())

            if warnings:
                for warning in warnings:
                    st.warning(warning)
            else:
                st.caption("No recorded indicator warnings.")

            definition = get_indicator(item.series_id)

            st.markdown(
                f"[Original FRED series]"
                f"({definition.source_url})"
            )

    st.caption(
        "Observation age and cache age describe different "
        "properties. These ages were calculated when the "
        "snapshot was generated. A recently retrieved "
        "historical observation can still be old."
    )
