from ama import tag


def test_penalty_picks_assessed_amount_over_statutory_max():
    t = ("FinCEN may impose a civil money penalty of $25,000 for each willful violation. "
         "FinCEN will impose a civil money penalty of $140,000,000 against the Bank.")
    assert tag.penalty(t) == 140_000_000


def test_penalty_million_word():
    assert tag.penalty("agrees to pay a civil money penalty of $3.5 million") == 3_500_000
