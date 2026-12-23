from __future__ import annotations

from datetime import date
from pathlib import Path

from state_license_radar.adapters.california_dca import CaliforniaDCAAdapter
from state_license_radar.adapters.florida_dbpr import FloridaDBPRAdapter
from state_license_radar.adapters.texas_tdlr import TexasTDLRAdapter
from state_license_radar.csvutil import read_csv_rows


AS_OF = date(2026, 12, 23)


def test_florida_parses_establishments_and_skips_individuals(data_dir: Path) -> None:
    adapter = FloridaDBPRAdapter()
    records = adapter.load(sample=True, data_dir=data_dir, since_days=120, as_of=AS_OF)
    names = {record.practice_name for record in records}
    assert "Lumen Aesthetics" in names
    assert "Bayfront Laser Studio" in names
    assert "Vintage Cut Salon" not in names
    assert all(record.state == "FL" for record in records)
    transferred = [record for record in records if record.practice_name == "Bayfront Laser Studio"]
    assert transferred and transferred[0].event_type == "transferred"


def test_florida_headerless_dbpr_row() -> None:
    adapter = FloridaDBPRAdapter()
    row = {
        "col_0": "03",
        "col_1": "CE",
        "col_2": "DOE JANE",
        "col_3": "Jane Doe Skin Spa",
        "col_4": "CE",
        "col_5": "10 Ocean Dr",
        "col_6": "",
        "col_7": "",
        "col_8": "Miami",
        "col_9": "FL",
        "col_10": "33139",
        "col_11": "23",
        "col_12": "CE9990001",
        "col_13": "C",
        "col_14": "",
        "col_15": "11/01/2026",
        "col_16": "11/01/2026",
        "col_17": "10/31/2028",
    }
    record = adapter.parse_row(row)
    assert record is not None
    assert record.license_number == "CE9990001"
    assert record.practice_name == "Jane Doe Skin Spa"
    assert record.city == "Miami"


def test_texas_parses_cosmo_salons_and_skips_operators(data_dir: Path) -> None:
    adapter = TexasTDLRAdapter()
    records = adapter.load(sample=True, data_dir=data_dir, since_days=120, as_of=AS_OF)
    names = {record.practice_name for record in records}
    assert "Shoal Creek Aesthetics" in names
    assert "Rainey Street Laser" in names
    assert "Old Town Beauty" not in names
    assert "Hannah Cole Operator" not in names
    austin = next(record for record in records if record.practice_name == "Shoal Creek Aesthetics")
    assert austin.city == "Austin"
    assert austin.zip_code == "78701"


def test_california_parses_org_establishments(data_dir: Path) -> None:
    adapter = CaliforniaDCAAdapter()
    records = adapter.load(sample=True, data_dir=data_dir, since_days=120, as_of=AS_OF)
    names = {record.practice_name for record in records}
    assert "Sunset Glow Aesthetics" in names
    assert "Hayes Valley Laser" in names
    assert "Pasadena Classic Cuts" not in names
    assert all(record.license_type == "Establishment" for record in records)


def test_input_csv_mode(data_dir: Path) -> None:
    adapter = FloridaDBPRAdapter()
    records = adapter.load(
        input_csv=data_dir / "sample_fl_dbpr.csv",
        since_days=120,
        as_of=AS_OF,
    )
    assert len(records) >= 4
    rows = read_csv_rows(data_dir / "sample_fl_dbpr.csv")
    assert rows[0]["occupation code"] == "CE"
