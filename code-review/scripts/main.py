#!/usr/bin/env python3
"""Готовит черновики ревью в GitLab и GitHub без публикации.

Нужны Python 3.10+ и локально авторизованный glab (GitLab) или gh (GitHub).
URL должен указывать на конкретный HTTPS MR (/group/project/-/merge_requests/42)
или PR (/owner/repo/pull/42). Провайдер определяется по форме URL;
при необходимости его можно указать через --provider gitlab или --provider github.

Агент проводит ревью по инструкции SKILL.md и сам вызывает команды.
Скрипт не анализирует код и не читает чат. При локальном ревью агент
не запускает скрипт.

- snapshot: до ревью MR/PR считывает текущую версию diff без записи на сервер.
  Агент сохраняет её, чтобы потом сверить привязки замечаний.
- preview: после выбора замечаний сверяет версию diff и показывает, какие
  замечания попадут на строки (inline), а какие будут общими (general).
  На сервер ничего не записывает.
- create: после подтверждения пользователя повторно проверяет версию diff
  и создаёт черновики. Если версия изменилась, останавливается. Публикует
  ревью сам пользователь в веб-интерфейсе.

Examples:
    Из каталога скилла code-review, с одним и тем же URL:

        python scripts/main.py snapshot "<URL>"
        python scripts/main.py preview "<URL>" --findings findings.json
        python scripts/main.py create "<URL>" --findings findings.json

    Агент передаёт данные из ревью скрипту через UTF-8 JSON-файл с полями
    url (тот же URL), snapshot (объект из вывода snapshot, не строка) и
    findings (выбранные пользователем замечания). Для preview и create
    используется один и тот же файл.

    Для общего замечания достаточно {"body": "Текст в Markdown"}.
    Для построчного добавьте path (путь от корня репозитория), side
    (old до изменения или new после) и line (номер строки файла от 1).
"""

import argparse
import json
import sys
from pathlib import Path

from src.cli_api import CliApi, Provider, Target
from src.json_data import DraftError, json_object, json_objects
from src.models import Finding
from src.providers import DraftRemote, GitHubRemote, GitLabRemote
from src.workflow import ReviewDrafts


def main() -> int:
    """Обрабатывает CLI-команду и возвращает 0 при успехе или 1 при ошибке."""
    parser = argparse.ArgumentParser(description="Preview and create review drafts without publishing.")
    parser.add_argument("action", choices=("snapshot", "preview", "create"))
    parser.add_argument("url", help="HTTPS GitLab merge request or GitHub pull request URL")
    parser.add_argument("--provider", choices=("gitlab", "github"))
    parser.add_argument("--findings", type=Path, help="UTF-8 JSON file for preview/create")
    args = parser.parse_args()
    url: str = args.url
    provider: Provider | None = args.provider
    findings_file: Path | None = args.findings
    try:
        target = Target.parse(url, provider)
        api = CliApi(target)
        remote: DraftRemote = GitLabRemote(api) if target.provider == "gitlab" else GitHubRemote(api)
        if args.action == "snapshot":
            print(json.dumps(remote.snapshot()))
            return 0
        if findings_file is None:
            raise DraftError("preview and create require --findings.")
        document = json_object(json.loads(findings_file.read_text(encoding="utf-8-sig")), "findings file")
        if document.get("url") != url:
            raise DraftError("Findings were prepared for a different MR/PR URL.")
        snapshot = json_object(document.get("snapshot"), "snapshot")
        findings = [Finding.from_json(item) for item in json_objects(document.get("findings"), "findings")]
        plan = ReviewDrafts(remote).prepare(snapshot, findings)
        if args.action == "preview":
            print(json.dumps(plan.as_json(), indent=2))
        else:
            remote.create(snapshot, plan)
        return 0
    except (DraftError, OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
