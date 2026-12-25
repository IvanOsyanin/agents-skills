"""Адреса MR/PR и запросы через локальные glab и gh."""

import json
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote, unquote, urlsplit

from .json_data import DraftError, JsonObject, json_objects

Provider = Literal["gitlab", "github"]


@dataclass(frozen=True)
class Target:
    """Адрес конкретного запроса на ревью, разобранный из ссылки.

    Attributes:
        provider: Платформа, определяющая CLI и схему API.
        host: Хост для выбора локальной авторизации в CLI.
        endpoint: Путь к MR или PR относительно корня API.
    """

    provider: Provider
    host: str
    endpoint: str

    @classmethod
    def parse(cls, url: str, provider: Provider | None = None) -> "Target":
        """Определяет платформу и строит путь API из пользовательской ссылки.

        Args:
            url: HTTPS-ссылка на конкретный MR или PR.
            provider: Если указан, ссылка должна соответствовать этой платформе.

        Returns:
            Цель с хостом и путём API; для GitLab путь группы закодирован
            как один сегмент, включая вложенные группы.

        Raises:
            DraftError: Ссылка не соответствует поддерживаемому формату.
        """
        parsed = urlsplit(url)
        host = parsed.hostname
        if (parsed.scheme != "https" or not host or not re.fullmatch(r"[a-zA-Z0-9.-]+", parsed.netloc)
                or parsed.query or parsed.fragment):
            raise DraftError("Use the HTTPS MR/PR URL without credentials, port, query or fragment.")
        path = unquote(parsed.path).rstrip("/")
        patterns: dict[Provider, str] = {
            "gitlab": r"/([\w.-]+(?:/[\w.-]+)+)/-/merge_requests/([1-9]\d*)",
            "github": r"/([\w.-]+/[\w.-]+)/pull/([1-9]\d*)",
        }
        for candidate, pattern in patterns.items():
            if provider is not None and candidate != provider:
                continue
            match = re.fullmatch(pattern, path)
            if not match or any(part in {".", ".."} for part in match[1].split("/")):
                continue
            if candidate == "gitlab":
                return cls(candidate, host, f"projects/{quote(match[1], safe='')}/merge_requests/{match[2]}")
            return cls(candidate, host, f"repos/{quote(match[1], safe='/')}/pulls/{match[2]}")
        raise DraftError("Expected a GitLab MR or GitHub PR URL matching the provider.")


class CliApi:
    """Выполняет запросы через локально авторизованный glab или gh."""

    def __init__(self, target: Target) -> None:
        """Выбирает CLI и хост для указанной цели.

        Args:
            target: Платформа, хост и путь запроса на ревью.
        """
        self.endpoint = target.endpoint
        self.command = ["glab" if target.provider == "gitlab" else "gh", "api", "--hostname", target.host]

    def request(self, suffix: str = "", *, endpoint: str | None = None,
                payload: JsonObject | None = None) -> object:
        """Читает JSON из API или отправляет JSON-тело для создания черновика.

        Args:
            suffix: Часть пути после адреса MR или PR, включая параметры запроса.
            endpoint: Необязательная замена основного пути, например для /user.
            payload: Тело POST-запроса. Без него выполняется GET.

        Returns:
            Декодированный ответ API; его схему проверяет вызывающий код.

        Raises:
            DraftError: CLI отсутствует, завершился с ошибкой или истёк таймаут.
            ValueError: Ответ не является допустимым JSON.
        """
        route = (self.endpoint if endpoint is None else endpoint) + suffix
        args = [*self.command, route]
        if payload is not None:
            args += ["--method", "POST", "--input", "-"]
        try:
            result = subprocess.run(
                args, input=json.dumps(payload) if payload is not None else "",
                capture_output=True, encoding="utf-8", timeout=60, check=False,
            )
        except FileNotFoundError:
            raise DraftError(f"Install and authenticate {args[0]} first.") from None
        except subprocess.TimeoutExpired:
            raise DraftError("API call timed out. Recheck remote drafts before retrying.") from None
        if result.returncode:
            status = re.search(r"\b(?:401|403|404|409|422|429|5\d\d)\b", result.stderr)
            hint = f" (HTTP {status[0]})" if status else ""
            raise DraftError(f"{args[0]} API request failed{hint}: {route}. Check auth, permissions and remote state.")
        return json.loads(result.stdout)

    def pages(self, suffix: str) -> Iterator[JsonObject]:
        """Перебирает записи API по страницам, пока не встретится неполная страница.

        Args:
            suffix: Относительный путь к коллекции без параметров запроса.

        Yields:
            По одному объекту коллекции в порядке ответа сервера.

        Raises:
            DraftError: Ответ не является массивом объектов или превышен лимит
                страниц. Ошибки запроса также передаются вызывающему коду.
        """
        for page in range(1, 1001):
            batch = json_objects(self.request(f"{suffix}?per_page=100&page={page}"), suffix)
            yield from batch
            if len(batch) < 100:
                return
        raise DraftError("Pagination limit exceeded.")
