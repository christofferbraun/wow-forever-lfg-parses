from forever_lfg_parses.parses import metric_for_listing, resolve_role, role_rank


def test_listing_role_beats_class_and_unknown_sorts_last():
    assert resolve_role("DAMAGER", "PRIEST") == "DPS"
    assert resolve_role("HEALER", "MAGE") == "HEALER"
    assert resolve_role("TANK", "WARRIOR") == "TANK"
    assert resolve_role(None, "HUNTER") == "DPS"
    assert resolve_role(None, "WARLOCK") == "DPS"
    assert resolve_role(None, "PRIEST") == "UNKNOWN"
    assert resolve_role(None, "DRUID") == "UNKNOWN"
    assert role_rank("DAMAGER") < role_rank("HEALER") < role_rank("TANK") < role_rank(None, "PRIEST")


def test_metric_matches_resolved_role():
    assert metric_for_listing("HEALER") == "hps"
    assert metric_for_listing("DAMAGER") == "dps"
    assert metric_for_listing("TANK") == "dps"
    assert metric_for_listing(None, class_name="ROGUE") == "dps"
    assert metric_for_listing(None, class_name="PRIEST") == "dps"
