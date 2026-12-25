"""BorderWise V10.1 investment mathematics tests."""

import pytest

from engine.investment_math import (
    present_value,
    future_value,
    discounted_cashflows,
    net_present_value,
    internal_rate_of_return,
    return_on_investment,
    profitability_index,
    payback_period,
    break_even_annual_benefit,
    analyze_investment,
    sign_changes
)


def test_present_value():
    assert present_value(
        1100, 0.10, 1
    ) == pytest.approx(1000)


def test_future_value():
    assert future_value(
        1000, 0.10, 2
    ) == pytest.approx(1210)


def test_pv_fv_inverse():
    assert present_value(
        future_value(1000, 0.05, 10),
        0.05,
        10
    ) == pytest.approx(1000)


def test_zero_discount_rate():
    assert present_value(1000, 0, 10) == 1000


def test_zero_period():
    assert future_value(1000, 0.10, 0) == 1000


def test_discounted_cashflows():
    assert discounted_cashflows(
        [-1000, 1100], 0.10
    ) == pytest.approx([-1000, 1000])


def test_npv_zero():
    assert net_present_value(
        [-1000, 1100], 0.10
    ) == pytest.approx(0)


def test_npv_positive():
    assert net_present_value(
        [-1000, 1200], 0.10
    ) > 0


def test_npv_negative():
    assert net_present_value(
        [-1000, 900], 0.10
    ) < 0


def test_npv_zero_rate():
    assert net_present_value(
        [-1000, 600, 600], 0
    ) == 200


def test_irr_known():
    assert internal_rate_of_return(
        [-1000, 1100]
    ) == pytest.approx(0.10)


def test_irr_negative():
    assert internal_rate_of_return(
        [-1000, 800]
    ) == pytest.approx(-0.20)


def test_irr_zero():
    assert internal_rate_of_return(
        [-1000, 1000]
    ) == pytest.approx(0, abs=1e-10)


def test_irr_npv_identity():

    flows = [-1000, 400, 400, 400]

    irr = internal_rate_of_return(flows)

    assert net_present_value(
        flows, irr
    ) == pytest.approx(0, abs=1e-7)


def test_irr_multiple_sign_changes():
    assert internal_rate_of_return(
        [-100, 230, -132]
    ) is None


def test_irr_all_positive():
    assert internal_rate_of_return(
        [100, 200]
    ) is None


def test_irr_all_negative():
    assert internal_rate_of_return(
        [-100, -200]
    ) is None


def test_irr_leading_zero():
    assert internal_rate_of_return(
        [0, -1000, 1100]
    ) == pytest.approx(0.10)


def test_irr_reversed_investment():
    assert internal_rate_of_return(
        [1000, -1100]
    ) is None


def test_roi():
    assert return_on_investment(
        [-1000, 1500]
    ) == pytest.approx(0.50)


def test_roi_negative():
    assert return_on_investment(
        [-1000, 500]
    ) == pytest.approx(-0.50)


def test_roi_without_cost():
    assert return_on_investment(
        [0, 100]
    ) is None


def test_profitability_index():
    assert profitability_index(
        [-1000, 1100], 0.10
    ) == pytest.approx(1)


def test_profitability_without_cost():
    assert profitability_index(
        [100, 200], 0.05
    ) is None


def test_payback():
    assert payback_period(
        [-1000, 400, 400, 400]
    ) == pytest.approx(2.5)


def test_payback_not_reached():
    assert payback_period(
        [-1000, 100, 100]
    ) is None


def test_discounted_payback():
    assert payback_period(
        [-1000, 1100], 0.10
    ) == pytest.approx(1)


def test_payback_multiple_sign_changes():
    assert payback_period(
        [-100, 200, -300]
    ) is None


def test_break_even_zero_rate():
    assert break_even_annual_benefit(
        [-1000], 0, 1, 5
    ) == pytest.approx(200)


def test_break_even_npv_identity():

    costs = [-1000, -1000]

    benefit = break_even_annual_benefit(
        costs, 0.05, 2, 5
    )

    flows = costs + [benefit] * 5

    assert net_present_value(
        flows, 0.05
    ) == pytest.approx(0, abs=1e-8)


def test_sign_changes():
    assert sign_changes(
        [-100, 0, 200, 0, -50]
    ) == 2


def test_analysis_accounting():

    result = analyze_investment(
        [-1000, 600, 600], 0.05
    )

    assert result["npv"] == pytest.approx(
        result["present_value_benefit"]
        - result["present_value_cost"]
    )


def test_analysis_cumulative():

    result = analyze_investment(
        [-1000, 600, 600], 0.05
    )

    assert result[
        "cumulative_cashflows"
    ] == [-1000, -400, 200]

    assert result[
        "cumulative_discounted_cashflows"
    ][-1] == pytest.approx(result["npv"])


def test_no_mutation():

    flows = [-1000, 600, 600]

    analyze_investment(flows, 0.05)

    assert flows == [-1000, 600, 600]


@pytest.mark.parametrize(
    "rate",
    [-1, -2, float("nan"), float("inf")]
)
def test_invalid_rate(rate):

    with pytest.raises(ValueError):
        present_value(1000, rate, 1)


@pytest.mark.parametrize(
    "periods",
    [-1, 1.5, True]
)
def test_invalid_periods(periods):

    with pytest.raises(ValueError):
        future_value(1000, 0.05, periods)


def test_empty_cashflows():

    with pytest.raises(ValueError):
        net_present_value([], 0.05)


def test_nonfinite_cashflows():

    with pytest.raises(ValueError):
        net_present_value(
            [-1000, float("nan")], 0.05
        )


def test_invalid_benefit_years():

    with pytest.raises(ValueError):
        break_even_annual_benefit(
            [-1000], 0.05, 1, 0
        )


def test_positive_cost_cashflow():

    with pytest.raises(ValueError):
        break_even_annual_benefit(
            [1000], 0.05, 1, 5
        )


def test_payback_floating_point_boundary():

    assert payback_period(
        [-1000, 1100], 0.10
    ) == pytest.approx(1)


def test_payback_large_investment_boundary():

    assert payback_period(
        [-1000000, 1100000], 0.10
    ) == pytest.approx(1)


def test_payback_genuine_small_shortfall():

    assert payback_period(
        [-1000, 999.99]
    ) is None


def test_payback_discounted_real_shortfall():

    assert payback_period(
        [-1000, 1099.99], 0.10
    ) is None


def test_payback_fractional_recovery():

    assert payback_period(
        [-1000, 300, 800]
    ) == pytest.approx(1.875)


def test_payback_exact_multiple_periods():

    assert payback_period(
        [-1000, 500, 500]
    ) == pytest.approx(2)
