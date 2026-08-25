from app.services.questions import EVALUATION_QUESTIONS, validate_read_only_sql


def test_allows_a_single_select_query():
    assert validate_read_only_sql("SELECT * FROM orders")


def test_rejects_mutation_and_multiple_statements():
    assert not validate_read_only_sql("DELETE FROM orders")
    assert not validate_read_only_sql("SELECT * FROM orders; DELETE FROM orders")


def test_evaluation_set_has_portfolio_sized_coverage():
    assert 30 <= len(EVALUATION_QUESTIONS) <= 50
