from src.crawler.audit_dataset import next_stage_target


def test_next_stage_target_progresses_by_staged_crawl_gate() -> None:
    assert next_stage_target(413) == 500
    assert next_stage_target(531) == 1000
    assert next_stage_target(1200) == 3000
    assert next_stage_target(3500) == 7000
