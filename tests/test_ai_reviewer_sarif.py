import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from ai_reviewer import (
    AiCodeReviewer,
    FileReviewResult,
    ProjectReviewReport,
    ReviewCategory,
    ReviewFinding,
    ReviewSeverity,
)


def make_report():
    findings = [
        ReviewFinding("id-critical", ReviewSeverity.CRITICAL, ReviewCategory.SECURITY, "critical msg", "src/a.py", 1, 2, "fix critical", rules=["SEC-CRIT"]),
        ReviewFinding("id-error", ReviewSeverity.ERROR, ReviewCategory.BEST_PRACTICE, "error msg", "src/a.py", 2, rules=["BP-ERR"]),
        ReviewFinding("id-warning", ReviewSeverity.WARNING, ReviewCategory.STYLE, "warning msg", "src/a.py", 3, rules=["STYLE-WARN"]),
        ReviewFinding("id-info", ReviewSeverity.INFO, ReviewCategory.DOCUMENTATION, "info msg", "src/a.py", 4, rules=["DOC-INFO"]),
        ReviewFinding("id-suggestion", ReviewSeverity.SUGGESTION, ReviewCategory.MAINTAINABILITY, "suggest msg", "src/a.py", 5, suggestion="try this", rules=["MAINT-SUG"]),
    ]
    return ProjectReviewReport(
        timestamp="2026-01-01T00:00:00",
        project_path=".",
        total_files=1,
        reviewed_files=1,
        total_findings=len(findings),
        critical_findings=1,
        errors=1,
        warnings=1,
        info_findings=1,
        suggestions=1,
        file_results=[FileReviewResult("src/a.py", "python", 5, findings=findings)],
        summary="test",
    )


import unittest


class SarifOutputTests(unittest.TestCase):
    def test_sarif_contains_one_result_per_severity_with_expected_levels(self):
        sarif = json.loads(AiCodeReviewer().generate_report_sarif(make_report()))
        results = sarif["runs"][0]["results"]
        levels = {r["ruleId"]: r["level"] for r in results}
        self.assertEqual(levels["SEC-CRIT"], "error")
        self.assertEqual(levels["BP-ERR"], "error")
        self.assertEqual(levels["STYLE-WARN"], "warning")
        self.assertEqual(levels["DOC-INFO"], "note")
        self.assertEqual(levels["MAINT-SUG"], "note")
        for result in results:
            location = result["locations"][0]["physicalLocation"]
            self.assertEqual(location["artifactLocation"]["uri"], "src/a.py")
            self.assertGreaterEqual(location["region"]["startLine"], 1)
            self.assertTrue(result["message"]["text"])

    def test_sarif_output_is_deterministic(self):
        reviewer = AiCodeReviewer()
        self.assertEqual(reviewer.generate_report_sarif(make_report()), reviewer.generate_report_sarif(make_report()))


if __name__ == "__main__":
    unittest.main()
