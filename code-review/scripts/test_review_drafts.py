import unittest
from unittest.mock import Mock, patch

from src.cli_api import CliApi, Target
from src.json_data import DraftError, JsonObject, json_object
from src.models import DiffFile, DraftPlan, Finding, Location, Side
from src.providers import GitHubRemote, GitLabRemote
from src.workflow import ReviewDrafts

PATCH = "@@ -4,2 +4,3 @@\n context\n-before\n+after\n+extra\n"
SNAPSHOT: JsonObject = {"base": "base", "start": "start", "head": "head", "version": 1}


def finding(path: str, side: Side, line: int) -> Finding:
    return Finding("Check this.", Location(path, side, line))


class ReviewDraftTests(unittest.TestCase):
    def test_gitlab_encodes_nested_group_and_uses_both_paths(self) -> None:
        self.assertEqual(Target.parse("https://git.example.org/a/b/c/-/merge_requests/9"),
                         Target("gitlab", "git.example.org", "projects/a%2Fb%2Fc/merge_requests/9"))
        remote = GitLabRemote(Mock(spec=CliApi))
        with patch.object(remote, "check_snapshot"), patch.object(
            remote, "files", return_value=[DiffFile("old.py", "new.py", PATCH)],
        ):
            plan = ReviewDrafts(remote).prepare(SNAPSHOT, [finding("old.py", "old", 5),
                                                           finding("new.py", "new", 5),
                                                           finding("new.py", "new", 4)])
        removed, added, context = (json_object(p["position"], "test position") for p in plan.inline)
        self.assertEqual((removed["old_path"], removed["new_path"]), ("old.py", "new.py"))
        self.assertEqual(removed["old_line"], 5)
        self.assertNotIn("new_line", removed)
        self.assertEqual(added["new_line"], 5)
        self.assertNotIn("old_line", added)
        self.assertEqual((context["old_line"], context["new_line"]), (4, 4))

    def test_github_deleted_line_uses_left_and_post_rename_path(self) -> None:
        remote = GitHubRemote(Mock(spec=CliApi))
        with patch.object(remote, "check_snapshot"), patch.object(
            remote, "files", return_value=[DiffFile("old.py", "new.py", PATCH)],
        ):
            plan = ReviewDrafts(remote).prepare(SNAPSHOT, [finding("old.py", "old", 5)])
        self.assertEqual(plan.inline, [{"path": "new.py", "line": 5, "side": "LEFT", "body": "Check this."}])

    def test_missing_anchor_falls_back_without_losing_valid_inline_item(self) -> None:
        remote = GitHubRemote(Mock(spec=CliApi))
        with patch.object(remote, "check_snapshot"), patch.object(
            remote, "files", return_value=[DiffFile("old.py", "new.py", PATCH)],
        ):
            plan = ReviewDrafts(remote).prepare(SNAPSHOT, [finding("new.py", "new", 5),
                                                           finding("new.py", "new", 99), Finding("General.")])
        self.assertEqual(len(plan.inline), 1)
        self.assertIn("new.py:99", plan.general[0])
        self.assertEqual(plan.general[1], "General.")

    def test_truncated_patch_has_no_inline_anchors(self) -> None:
        self.assertFalse(DiffFile("old.py", "new.py", PATCH.rsplit("+extra", 1)[0]).anchors())

    def test_github_general_comment_is_in_pending_review_body(self) -> None:
        api = Mock(spec=CliApi)
        api.pages.return_value = []
        api.request.side_effect = [{"id": 1}, {"id": 2, "state": "PENDING"}]
        remote = GitHubRemote(api)
        with patch.object(remote, "check_snapshot"), patch.object(remote, "files") as files:
            remote.create(SNAPSHOT, ReviewDrafts(remote).prepare(SNAPSHOT, [Finding("General.")]))
            files.assert_not_called()
        api.request.assert_called_with("/reviews", payload={"body": "General.", "commit_id": "head"})

    def test_gitlab_general_comment_is_an_unpositioned_draft(self) -> None:
        api = Mock(spec=CliApi)
        api.pages.return_value = []
        api.request.return_value = {"id": 2}
        remote = GitLabRemote(api)
        with patch.object(remote, "check_snapshot"):
            plan = ReviewDrafts(remote).prepare(SNAPSHOT, [Finding("General.")])
            remote.create(SNAPSHOT, plan)
            args, kwargs = api.request.call_args
            self.assertEqual(args, ("/draft_notes",))
            self.assertEqual(set(kwargs["payload"]), {"note"})
            api.pages.return_value = [kwargs["payload"]]
            api.request.reset_mock()
            remote.create(SNAPSHOT, plan)
        api.request.assert_not_called()

    def test_stale_snapshot_never_writes_even_for_general_comments(self) -> None:
        api = Mock(spec=CliApi)
        remote = GitLabRemote(api)
        with (
            patch.object(remote, "check_snapshot", side_effect=DraftError("Diff changed.")),
            self.assertRaises(DraftError),
        ):
            remote.create(SNAPSHOT, DraftPlan([], ["General."]))
        api.request.assert_not_called()

    def test_invalid_target_raises_draft_error(self) -> None:
        with self.assertRaises(DraftError):
            Target.parse("https://example.org/no-review-here")

    def test_json_validation_rejects_boolean_line_number(self) -> None:
        with self.assertRaises(DraftError):
            Finding.from_json({"body": "Check", "path": "a.py", "side": "new", "line": True})
