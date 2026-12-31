from forever_lfg_parses.zones import zone_from_activity_id, zone_from_listing, zone_from_text


def test_activity_ids_map_only_hyjal_and_barrow():
    assert zone_from_activity_id(1987) == 3002
    assert zone_from_activity_id(1988) == 3003
    assert zone_from_activity_id(838) is None
    assert zone_from_activity_id(1612) is None
    assert zone_from_activity_id(1991) is None
    assert zone_from_listing([1987]) == 3002
    assert zone_from_listing([838]) is None
    assert zone_from_listing([796]) is None


def test_listing_text_abbreviations():
    assert zone_from_text("Hyjal Summit") == 3002
    assert zone_from_text("HS pug") == 3002
    assert zone_from_text("Hyjal") == 3002
    assert zone_from_text("Barrow Deeps") == 3003
    assert zone_from_text("BD need healer") == 3003
    assert zone_from_text("Onyxia") is None
    assert zone_from_text("Ony") is None
    assert zone_from_text("Wailing Caverns") is None
    assert zone_from_text("Mount Hyjal") is None
    assert zone_from_listing(board_key="ONY", texts=["Onyxia"]) is None
    assert zone_from_listing(board_key="HYJAL", texts=["Hyjal"]) is None
