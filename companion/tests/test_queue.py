from forever_lfg_parses.queue import LookupQueue


def test_recent_names_are_popped_first():
    queue = LookupQueue()
    queue.push({"key": "old name", "name": "Old Name", "lastSeen": 10})
    queue.push({"key": "new name", "name": "New Name", "lastSeen": 50})
    queue.push({"key": "mid name", "name": "Mid Name", "lastSeen": 20})
    assert queue.pop()["key"] == "new name"
    assert queue.pop()["key"] == "mid name"
    assert queue.pop()["key"] == "old name"
    assert queue.pop() is None


def test_requeue_updates_priority_without_duplicating():
    queue = LookupQueue()
    queue.push({"key": "ayo xd", "name": "Ayo Xd", "lastSeen": 1})
    queue.push({"key": "other name", "name": "Other Name", "lastSeen": 5})
    queue.push({"key": "ayo xd", "name": "Ayo Xd", "lastSeen": 9})
    assert len(queue) == 2
    assert queue.pop()["key"] == "ayo xd"
    assert queue.pop()["key"] == "other name"


def test_role_priority_then_recent_within_role():
    queue = LookupQueue()
    queue.push({"key": "tank-new", "name": "Tank New", "role": "TANK", "lastSeen": 90})
    queue.push({"key": "heal-old", "name": "Heal Old", "role": "HEALER", "lastSeen": 10})
    queue.push({"key": "dps-old", "name": "Dps Old", "role": "DAMAGER", "lastSeen": 20})
    queue.push({"key": "dps-new", "name": "Dps New", "role": "DAMAGER", "lastSeen": 80})
    queue.push({"key": "mage", "name": "Mage Pure", "class": "MAGE", "lastSeen": 70})
    queue.push({"key": "unknown", "name": "Unknown Role", "class": "PRIEST", "lastSeen": 100})
    queue.push({"key": "heal-new", "name": "Heal New", "role": "HEALER", "lastSeen": 60})
    order = [queue.pop()["key"] for _ in range(7)]
    assert order == [
        "dps-new",
        "mage",
        "dps-old",
        "heal-new",
        "heal-old",
        "tank-new",
        "unknown",
    ]


def test_pop_batch_respects_size():
    queue = LookupQueue()
    for index in range(5):
        queue.push({"key": f"player {index}", "name": f"Player {index}", "lastSeen": index})
    batch = queue.pop_batch(3)
    assert [row["key"] for row in batch] == ["player 4", "player 3", "player 2"]
    assert len(queue) == 2
