import unittest
from types import SimpleNamespace

from tools.playbook import rules_index as r


class IndexLines(unittest.TestCase):
    def test_one_line_per_rule_sorted_by_name_ignoring_case(self):
        got = r.index_lines([{"name": "beta", "purpose": "B"}, {"name": "Alpha", "purpose": "A"}])
        self.assertEqual(got, ["Alpha: A", "beta: B"])

    def test_the_description_stands_in_for_a_missing_purpose(self):
        self.assertEqual(r.index_lines([{"name": "X", "purpose": "", "description": "from description"}]), ["X: from description"])

    def test_a_purpose_that_only_repeats_the_name_gives_way_to_the_description(self):
        self.assertEqual(r.index_lines([{"name": "XReport", "purpose": "XReport", "description": "Lists X"}]), ["XReport: Lists X"])

    def test_a_name_repeated_by_both_is_listed_by_name_alone(self):
        self.assertEqual(r.index_lines([{"name": "XReport", "purpose": "XReport", "description": "xreport"}]), ["XReport"])

    def test_a_rule_with_neither_is_listed_by_name(self):
        self.assertEqual(r.index_lines([{"name": "X"}]), ["X"])

    def test_a_long_purpose_is_cut_and_whitespace_collapsed(self):
        line = r.index_lines([{"name": "X", "purpose": "word  " * 100}])[0]
        self.assertLessEqual(len(line), len("X: ") + r.PURPOSE_LIMIT)
        self.assertTrue(line.endswith("…"))
        self.assertNotIn("  ", line)

    def test_duplicates_by_name_keep_the_first_and_blank_names_are_dropped(self):
        got = r.index_lines([{"name": "X", "purpose": "first"}, {"name": "X", "purpose": "second"}, {"name": ""}])
        self.assertEqual(got, ["X: first"])

    def test_objects_with_attributes_work_like_dicts(self):
        self.assertEqual(r.index_lines([SimpleNamespace(name="X", purpose="p", description="d")]), ["X: p"])

    def test_it_is_far_smaller_than_the_full_summary(self):
        full = [{"name": f"Rule{i}", "purpose": "p" * 90, "description": "d" * 175, "readmeData": ""} for i in range(300)]
        import json
        self.assertLess(len("\n".join(r.index_lines(full))), len(json.dumps(full)) / 2.5)


if __name__ == "__main__":
    unittest.main()


class UnvettedMarker(unittest.TestCase):
    def test_a_local_rule_is_marked_and_a_global_one_is_not(self):
        got = r.index_lines([
            {"name": "LocalOne", "purpose": "Does a thing", "catalog": "localcatalog"},
            {"name": "GlobalOne", "purpose": "Does another", "catalog": "globalcatalog"},
            {"name": "NoField", "purpose": "Unknown origin"},
        ])
        self.assertEqual(got, ["GlobalOne: Does another", "LocalOne: Does a thing " + r.LOCAL_MARK, "NoField: Unknown origin"])


class FilterLines(unittest.TestCase):
    LINES = ["FetchOktaUsers: lists Okta users", "OktaMfaCheck: checks MFA enrollment for Okta", "FetchJiraIssues: lists Jira issues"]

    def test_no_search_and_no_limit_keeps_everything(self):
        self.assertEqual(r.filter_lines(self.LINES, None, None), self.LINES)

    def test_every_word_must_match_in_any_case(self):
        self.assertEqual(r.filter_lines(self.LINES, "OKTA mfa", None), [self.LINES[1]])

    def test_limit_cuts_the_result(self):
        self.assertEqual(r.filter_lines(self.LINES, "okta", 1), [self.LINES[0]])
        self.assertEqual(r.filter_lines(self.LINES, None, 2), self.LINES[:2])

    def test_no_match_is_an_empty_list(self):
        self.assertEqual(r.filter_lines(self.LINES, "azure", None), [])
