import pytest

from tests.conftest import temporary_database as temporary_database


@pytest.fixture
def quotation_database(temporary_database):
    with temporary_database("quotations") as database:
        yield database
