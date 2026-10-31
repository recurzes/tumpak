from collections import Counter

from app.domain import Outcome
from scripts.fake_data import generate_clean_dataset, plant_errors, read_dataset, write_dataset
from scripts.match_report import main, match_all


def directory_contents(path):
    return {file.name: file.read_bytes() for file in path.iterdir()}


def test_clean_dataset_has_the_specified_shape():
    dataset = generate_clean_dataset()

    assert len(dataset.vendors) == 5
    assert len(dataset.purchase_orders) == 50
    assert len(dataset.invoices) == 50
    assert all(1 <= len(po.lines) <= 5 for po in dataset.purchase_orders)
    assert dataset.goods_receipts
    assert dataset.planted_labels == []


def test_all_clean_invoices_come_back_clean():
    rows = match_all(generate_clean_dataset())

    assert len(rows) == 50
    assert all(row.outcome == Outcome.CLEAN and row.reason_codes == [] for row in rows)


def test_same_seed_writes_identical_files(tmp_path):
    write_dataset(plant_errors(generate_clean_dataset()), tmp_path / "first")
    write_dataset(plant_errors(generate_clean_dataset()), tmp_path / "second")

    assert directory_contents(tmp_path / "first") == directory_contents(tmp_path / "second")


def test_different_seed_writes_different_files(tmp_path):
    write_dataset(generate_clean_dataset(seed=1), tmp_path / "first")
    write_dataset(generate_clean_dataset(seed=2), tmp_path / "second")

    assert directory_contents(tmp_path / "first") != directory_contents(tmp_path / "second")


def test_about_15_percent_of_invoices_are_planted_across_all_five_problems():
    labels = plant_errors(generate_clean_dataset()).planted_labels

    assert len({label.invoice_number for label in labels}) == len(labels) == 8
    assert Counter(label.problem for label in labels) == {
        "price over": 2,
        "short delivery": 2,
        "total off": 2,
        "missing PO": 1,
        "missing receipt": 1,
    }


def test_planting_does_not_change_the_clean_dataset():
    clean = generate_clean_dataset()
    before = clean.model_dump()

    plant_errors(clean)

    assert clean.model_dump() == before


def test_every_planted_error_gets_exactly_its_expected_code_for_many_seeds():
    for seed in range(20):
        rows = match_all(plant_errors(generate_clean_dataset(seed), seed))

        assert [row for row in rows if not row.correct] == []
        assert sum(row.problem is not None for row in rows) == 8


def test_planted_invoices_still_add_up():
    planted = plant_errors(generate_clean_dataset())

    for invoice in planted.invoices:
        assert sum(line.amount for line in invoice.lines) == invoice.subtotal
        assert invoice.subtotal + invoice.tax == invoice.total


def test_dataset_survives_a_trip_through_the_files(tmp_path):
    planted = plant_errors(generate_clean_dataset())

    write_dataset(planted, tmp_path)

    assert read_dataset(tmp_path) == planted


def test_report_shows_all_50_with_everything_caught(tmp_path, capsys):
    exit_code = main(tmp_path)

    output = capsys.readouterr().out
    assert exit_code == 0
    assert output.count("INV-") == 50
    assert "Planted errors caught: 8/8" in output
    assert "False flags on clean invoices: 0/42" in output
