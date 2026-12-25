"""Подготовка построчных и общих замечаний к записи."""

from collections.abc import Sequence

from .json_data import DraftError, JsonObject
from .models import Anchor, DraftPlan, Finding, Location
from .providers import DraftRemote


class ReviewDrafts:
    """Готовит общий план черновиков, делегируя детали API адаптеру платформы."""

    def __init__(self, remote: DraftRemote) -> None:
        """Привязывает подготовку черновиков к одному MR или PR.

        Args:
            remote: Адаптер GitLab или GitHub для выбранной цели.
        """
        self.remote = remote

    def prepare(self, snapshot: JsonObject, findings: Sequence[Finding]) -> DraftPlan:
        """Сопоставляет замечания с diff без записи на сервер.

        Args:
            snapshot: Версия diff, сохранённая до начала ревью.
            findings: Замечания, выбранные для черновика.

        Returns:
            План без дублей. Если точную строку нельзя найти однозначно,
            замечание попадает в общие с указанием исходной координаты.

        Raises:
            DraftError: Замечаний нет, их текст недопустим или версия diff
                изменилась до либо во время чтения.
        """
        if not findings:
            raise DraftError("Select at least one finding.")
        for finding in findings:
            self.remote.validate_body(finding.body)
        self.remote.check_snapshot(snapshot)
        paths = {finding.location.path for finding in findings if finding.location is not None}
        by_location: dict[Location, list[Anchor]] = {}
        if paths:
            for file in self.remote.files(snapshot):
                if file.old_path not in paths and file.new_path not in paths:
                    continue
                for anchor in file.anchors():
                    if anchor.old_line is not None:
                        by_location.setdefault(Location(anchor.old_path, "old", anchor.old_line), []).append(anchor)
                    if anchor.new_line is not None:
                        by_location.setdefault(Location(anchor.new_path, "new", anchor.new_line), []).append(anchor)
        inline: list[JsonObject] = []
        general: list[str] = []
        for finding in findings:
            candidates = by_location.get(finding.location, []) if finding.location is not None else []
            if len(candidates) != 1:
                general.append(finding.general_body())
                continue
            payload = self.remote.inline_payload(snapshot, candidates[0], finding.body)
            if payload not in inline:
                inline.append(payload)
        self.remote.check_snapshot(snapshot)
        return DraftPlan(inline, list(dict.fromkeys(general)))
