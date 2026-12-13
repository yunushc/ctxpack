from ctxpack.benchmark.runner import (
    render_benchmark_markdown,
    run_benchmark,
)


def create_sample_project(root):
    (root / "main.py").write_text(
        "from helper import authenticate\n"
        "def login():\n"
        "    return authenticate()\n",
        encoding="utf-8",
    )
    (root / "helper.py").write_text(
        "def authenticate():\n"
        "    return True\n",
        encoding="utf-8",
    )
    (root / "notes.md").write_text(
        "Unrelated project notes and documentation.\n",
        encoding="utf-8",
    )


def test_benchmark_compares_safe_and_aggressive_modes(tmp_path):
    create_sample_project(tmp_path)

    result = run_benchmark(
        root=tmp_path,
        task="authentication login",
        max_tokens=10000,
    )

    assert result["scanned_files"] == 3
    assert result["total_estimated_tokens"] > 0
    assert result["average_tokens_per_file"] > 0
    assert set(result["modes"]) == {"safe", "aggressive"}

    safe = result["modes"]["safe"]
    aggressive = result["modes"]["aggressive"]

    assert safe["selected_files"] == 3
    assert aggressive["selected_files"] <= safe["selected_files"]
    assert aggressive["selected_tokens"] <= safe["selected_tokens"]
    assert safe["token_savings"] >= 0
    assert aggressive["token_savings"] >= 0
    assert safe["incremental_token_savings_vs_safe"] == 0
    assert aggressive["incremental_token_savings_vs_safe"] == max(
        0, safe["selected_tokens"] - aggressive["selected_tokens"]
    )


def test_benchmark_includes_stage_percentages(tmp_path):
    create_sample_project(tmp_path)

    result = run_benchmark(tmp_path, "authentication", 10000)

    expected_stages = {
        "scan",
        "dependency_analysis",
        "scoring",
        "token_estimation",
        "optimization",
        "total",
    }

    assert set(result["timings_seconds"]) == expected_stages
    assert set(result["timings_percent"]) == expected_stages
    assert result["timings_percent"]["total"] == 100.0

    for percentage in result["timings_percent"].values():
        assert 0 <= percentage <= 100


def test_markdown_report_contains_benchmark_metrics(tmp_path):
    create_sample_project(tmp_path)

    result = run_benchmark(tmp_path, "authentication", 10000)
    report = render_benchmark_markdown(result)

    assert "# ctxpack Benchmark Report" in report
    assert "Stage timings" in report
    assert "Safe vs Aggressive" in report
    assert "Average tokens per file" in report
    assert "Additional tokens saved vs Safe" in report


def test_benchmark_rejects_empty_task(tmp_path):
    create_sample_project(tmp_path)

    try:
        run_benchmark(tmp_path, "   ")
    except ValueError as error:
        assert "Task description" in str(error)
    else:
        raise AssertionError("Expected ValueError for empty task.")


def test_benchmark_rejects_invalid_token_budget(tmp_path):
    create_sample_project(tmp_path)

    try:
        run_benchmark(tmp_path, "authentication", max_tokens=0)
    except ValueError as error:
        assert "max_tokens" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid token budget.")


def test_benchmark_rejects_project_without_supported_files(tmp_path):
    (tmp_path / "image.bin").write_bytes(b"\x00\x01\x02")

    try:
        run_benchmark(tmp_path, "authentication")
    except ValueError as error:
        assert "No supported project files" in str(error)
    else:
        raise AssertionError("Expected ValueError for empty project.")
