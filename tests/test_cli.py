from click.testing import CliRunner

from social_audit.cli import main


def test_audit_demo_runs_and_exports(tmp_path):
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "audit",
            "--instagram",
            "demo_brand",
            "--linkedin",
            "demo-brand",
            "--demo",
            "--export",
            "json",
            "--output",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Overall Brand Score" in result.output
    assert (tmp_path / "demo_brand.json").exists()


def test_audit_requires_a_platform():
    runner = CliRunner()
    result = runner.invoke(main, ["audit"])
    assert result.exit_code != 0
    assert "Provide at least one" in result.output


def test_audit_compare_demo():
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "audit",
            "--instagram",
            "brand_a",
            "--compare-instagram",
            "brand_b",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Comparison" in result.output
