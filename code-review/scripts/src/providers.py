"""Адаптеры черновиков GitLab и GitHub."""

import hashlib
import json
import re
from abc import ABC, abstractmethod
from collections.abc import Iterator

from .cli_api import CliApi
from .json_data import DraftError, JsonObject, json_object, json_objects, text
from .models import Anchor, DiffFile, DraftPlan

QUICK_ACTION = re.compile(r"^\s*/[A-Za-z][\w-]*(?:\s|$)", re.MULTILINE)


class DraftRemote(ABC):
    """Общий контракт платформ: читать diff и создавать только черновики."""

    def __init__(self, api: CliApi) -> None:
        """Сохраняет клиент запросов к выбранной платформе.

        Args:
            api: Клиент, привязанный к конкретному MR или PR.
        """
        self.api = api

    @abstractmethod
    def snapshot(self) -> JsonObject:
        """Возвращает идентификаторы текущей версии diff для точного сравнения."""

    @abstractmethod
    def files(self, snapshot: JsonObject) -> Iterator[DiffFile]:
        """Перебирает доступные серверные патчи.

        Args:
            snapshot: Проверенная версия diff. Если API выдаёт только текущие
                патчи, вызывающий код сверяет версию ещё раз после чтения.

        Yields:
            Патчи с путями файла до и после изменения.
        """

    @abstractmethod
    def inline_payload(self, snapshot: JsonObject, anchor: Anchor, body: str) -> JsonObject:
        """Переводит проверенную привязку в формат конкретной платформы.

        Args:
            snapshot: Версия diff, в которой найдена строка.
            anchor: Точные серверные координаты строки.
            body: Текст замечания в Markdown.

        Returns:
            Тело построчного комментария для API.
        """

    @abstractmethod
    def create(self, snapshot: JsonObject, plan: DraftPlan) -> None:
        """Создаёт черновики без публикации и выводит их идентификаторы.

        Args:
            snapshot: Версия diff, для которой подготовлен план.
            plan: Построчные и общие замечания для записи.

        Raises:
            DraftError: Версия изменилась или платформа не подтвердила запись.
        """

    def validate_body(self, body: str) -> None:
        """Проверяет ограничения платформы на содержимое Markdown.

        Args:
            body: Текст замечания до преобразования в тело запроса.

        Raises:
            DraftError: Текст содержит запрещённую конструкцию.
        """

    def check_snapshot(self, expected: JsonObject) -> None:
        """Проверяет, что MR или PR не изменился после начала ревью.

        Args:
            expected: Идентификаторы версии diff, зафиксированные до ревью.

        Raises:
            DraftError: Текущая версия отличается от проверенной.
        """
        if self.snapshot() != expected:
            raise DraftError("MR/PR diff changed since review. Review the new version before creating drafts.")


class GitLabRemote(DraftRemote):
    """Создаёт отдельный Draft Note для каждого замечания в GitLab."""

    def snapshot(self) -> JsonObject:
        """Сверяет SHA последней собранной версии diff с метаданными MR."""
        versions = json_objects(self.api.request("/versions?per_page=1"), "GitLab diff versions")
        if not versions or versions[0].get("state") != "collected":
            raise DraftError("Latest GitLab diff is not ready.")
        version = versions[0]
        mr = json_object(self.api.request(), "GitLab MR")
        snapshot: JsonObject = {key: text(version, key + "_commit_sha") for key in ("base", "start", "head")}
        refs = json_object(mr.get("diff_refs") or {}, "GitLab diff refs")
        if any(refs.get(key + "_sha") != sha for key, sha in snapshot.items()) or mr.get("sha") != snapshot["head"]:
            raise DraftError("GitLab MR and latest diff version disagree; wait for the diff to update.")
        version_id = version.get("id")
        if type(version_id) is not int:
            raise DraftError("Expected an integer GitLab diff version ID.")
        return {**snapshot, "version": version_id}

    def files(self, snapshot: JsonObject) -> Iterator[DiffFile]:
        """Читает патчи конкретной версии, пропуская недоступные и слишком большие."""
        version_id = snapshot.get("version")
        if type(version_id) is not int:
            raise DraftError("Expected an integer GitLab diff version ID.")
        version = json_object(self.api.request(f"/versions/{version_id}"), "GitLab diff version")
        for item in json_objects(version.get("diffs"), "GitLab diffs"):
            if not (item.get("collapsed") or item.get("too_large")):
                patch = item.get("diff")
                yield DiffFile(text(item, "old_path"), text(item, "new_path"), patch if isinstance(patch, str) else None)

    def validate_body(self, body: str) -> None:
        """Отклоняет строки, похожие на команды GitLab Quick Actions."""
        if QUICK_ACTION.search(body):
            raise DraftError("GitLab draft text must not contain slash quick actions.")

    def inline_payload(self, snapshot: JsonObject, anchor: Anchor, body: str) -> JsonObject:
        """Строит position с SHA, обоими путями и доступными номерами строк."""
        position: JsonObject = {f"{key}_sha": text(snapshot, key) for key in ("base", "start", "head")}
        position.update(position_type="text", old_path=anchor.old_path, new_path=anchor.new_path)
        if anchor.old_line is not None:
            position["old_line"] = anchor.old_line
        if anchor.new_line is not None:
            position["new_line"] = anchor.new_line
        return {"position": position, "note": body}

    def create(self, snapshot: JsonObject, plan: DraftPlan) -> None:
        """Записывает черновики по одному, сверяя версию перед каждой записью.

        Неизменённые черновики пропускаются по скрытой метке в тексте. Если
        запись прервётся, уже созданные черновики останутся в MR.
        """
        self.check_snapshot(snapshot)
        existing: set[str] = set()
        for row in self.api.pages("/draft_notes"):
            lines = text(row, "note").splitlines()
            if lines:
                existing.add(lines[-1])
        payloads: list[JsonObject] = [*plan.inline, *({"note": value} for value in plan.general)]
        for payload in payloads:
            fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
            marker = f"<!-- review-drafts:{fingerprint} -->"
            if marker in existing:
                print("Skipped an existing GitLab draft.", flush=True)
                continue
            self.check_snapshot(snapshot)
            request = {**payload, "note": f"{text(payload, 'note')}\n\n{marker}"}
            draft = json_object(self.api.request("/draft_notes", payload=request), "GitLab draft")
            kind = "inline" if "position" in payload else "general"
            print(f"GitLab draft: {draft['id']} ({kind})", flush=True)


class GitHubRemote(DraftRemote):
    """Создаёт одно ревью GitHub в состоянии PENDING, не отправляя его."""

    def snapshot(self) -> JsonObject:
        """Возвращает SHA базовой и исходной веток PR для сравнения версий."""
        pr = json_object(self.api.request(), "GitHub PR")
        return {key: text(json_object(pr.get(key), key), "sha") for key in ("base", "head")}

    def files(self, snapshot: JsonObject) -> Iterator[DiffFile]:
        """Читает текущие патчи PR; вызывающий код повторно сверяет snapshot."""
        for item in self.api.pages("/files"):
            new_path = text(item, "filename")
            old_path, patch = item.get("previous_filename"), item.get("patch")
            yield DiffFile(old_path if isinstance(old_path, str) else new_path, new_path,
                           patch if isinstance(patch, str) else None)

    def inline_payload(self, snapshot: JsonObject, anchor: Anchor, body: str) -> JsonObject:
        """Выбирает LEFT для удалённой строки, RIGHT для остальных и новый путь."""
        # Unchanged context is on RIGHT; use the path after any rename.
        line, side = (anchor.old_line, "LEFT") if anchor.new_line is None else (anchor.new_line, "RIGHT")
        return {"path": anchor.new_path, "line": line, "side": side, "body": body}

    def create(self, snapshot: JsonObject, plan: DraftPlan) -> None:
        """Создаёт одно ревью с общими замечаниями в его основном тексте.

        Если у текущего пользователя уже есть PENDING-ревью, не меняет его
        и сообщает об этом. Запрос создания не содержит поля event.
        """
        self.check_snapshot(snapshot)
        user = json_object(self.api.request(endpoint="user"), "GitHub user")["id"]
        for review in self.api.pages("/reviews"):
            if review.get("state") == "PENDING" and json_object(review.get("user") or {}, "review user").get("id") == user:
                raise DraftError("You already have a pending GitHub review. Open it in GitHub; it was not modified.")
        self.check_snapshot(snapshot)
        payload: JsonObject = {"commit_id": text(snapshot, "head")}
        if plan.inline:
            payload["comments"] = plan.inline
        if plan.general:
            payload["body"] = "\n\n---\n\n".join(plan.general)
        review = json_object(self.api.request("/reviews", payload=payload), "GitHub review")
        if review.get("state") != "PENDING":
            raise DraftError("GitHub did not confirm a PENDING review. Inspect the PR before retrying.")
        print(f"Pending GitHub review: {review['id']} ({len(plan.inline)} inline, "
              f"{len(plan.general)} in the review body).")
