from india_quant.hypothesis_ledger import HypothesisLedger, hypothesis_hash


def test_ledger_records_rejection_once(tmp_path):
    ledger = HypothesisLedger(tmp_path / "ledger.jsonl")
    idea = "buy gold when rates fall"
    assert ledger.can_test(idea) is True
    ledger.record(idea, verdict="rejected", reason="failed sealed breaker")
    assert ledger.can_test(idea) is False
    ledger.record(idea, verdict="rejected", reason="duplicate attempt")
    assert len(ledger.rejections()) == 1
    assert ledger.rejections()[0]["hash"] == hypothesis_hash(idea)


def test_ledger_keeps_accepted_ideas_out_of_rejections(tmp_path):
    ledger = HypothesisLedger(tmp_path / "ledger.jsonl")
    ledger.record("momentum", verdict="accepted", reason="passed")
    assert ledger.rejections() == []


def test_ledger_survives_reopen(tmp_path):
    path = tmp_path / "nested" / "ledger.jsonl"
    HypothesisLedger(path).record("idea", verdict="rejected", reason="cost")
    reopened = HypothesisLedger(path)
    assert reopened.can_test("idea") is False


def test_ledger_refuses_bad_verdict(tmp_path):
    from pytest import raises
    with raises(ValueError):
        HypothesisLedger(tmp_path / "l.jsonl").record("x", verdict="maybe", reason="")
