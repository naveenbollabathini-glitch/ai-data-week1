import pandas as pd

from src.ingest import flatten_issues, load_sample, write_parquet


def test_flatten_dedupes_and_flattens_nested_fields():
    frame = flatten_issues(load_sample())

    # The sample has 4 records but id 101 appears twice -> 3 tidy rows.
    assert len(frame) == 3
    assert list(frame["id"]) == [101, 102, 103]

    first = frame.iloc[0]
    assert first["author"] == "data-dev"
    # Labels are flattened and sorted, so order in the JSON does not matter.
    assert first["label_names"] == "bug, spark"
    # The later duplicate wins because it has the newer updated_at.
    assert first["title"].endswith("(updated)")


def test_write_is_idempotent(tmp_path):
    frame = flatten_issues(load_sample())
    output = tmp_path / "issues.parquet"

    write_parquet(frame, output)
    first_read = pd.read_parquet(output)

    write_parquet(frame, output)
    second_read = pd.read_parquet(output)

    pd.testing.assert_frame_equal(first_read, second_read)
