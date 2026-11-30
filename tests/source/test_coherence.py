"""Les contrôles de cohérence : un contrôle qui n'examine rien échoue, un contrôle sans fautif passe (DEF-007)."""

import pytest

from simulator.coherence import Check, run

CHECK = Check("T01", "a rule", "o.id", "sale_order o where true", "o.amount_total < 0")


class FakeCursor:
    """Rend, dans l'ordre, le nombre de lignes examinées puis les fautives (nombre et exemples)."""

    def __init__(self, examined: int, faults: int, examples: list[str]):
        self.answers = [(examined,), (faults, examples)]
        self.queries: list[str] = []

    def execute(self, sql: str) -> None:
        self.queries.append(sql)

    def fetchone(self):
        return self.answers.pop(0)


@pytest.mark.feature("SOURCE-04")
def test_a_check_that_examines_no_row_fails_even_without_faults():
    (result,) = run(FakeCursor(examined=0, faults=0, examples=[]), [CHECK])
    assert not result.passed


@pytest.mark.feature("SOURCE-04")
def test_a_check_passes_when_it_examined_rows_and_found_no_fault():
    (result,) = run(FakeCursor(examined=12, faults=0, examples=[]), [CHECK])
    assert result.passed


@pytest.mark.feature("SOURCE-04")
def test_a_fault_fails_the_check_and_the_fault_condition_narrows_its_scope():
    cursor = FakeCursor(examined=12, faults=2, examples=["7", "9"])
    (result,) = run(cursor, [CHECK])
    assert not result.passed and result.examples == ["7", "9"]
    assert "from sale_order o where true and (o.amount_total < 0)" in cursor.queries[1]
