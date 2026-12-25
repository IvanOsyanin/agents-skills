"""Модели замечаний, координат diff и плана черновиков."""

import json
import re
from dataclasses import dataclass
from typing import Literal

from .json_data import DraftError, JsonObject, text

Side = Literal["old", "new"]
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass(frozen=True)
class Location:
    """Координата из ревью до сопоставления с серверным diff.

    Attributes:
        path: Путь относительно репозитория на выбранной стороне.
        side: Старая (old) или новая (new) версия файла.
        line: Номер строки в файле, начиная с 1; не смещение внутри diff.
    """

    path: str
    side: Side
    line: int


@dataclass(frozen=True)
class Finding:
    """Замечание с текстом Markdown и необязательной координатой.

    Attributes:
        body: Текст, который попадёт в черновик.
        location: Координата для построчной привязки или None для общего замечания.
    """

    body: str
    location: Location | None = None

    @classmethod
    def from_json(cls, item: JsonObject) -> "Finding":
        """Читает замечание из файла, подготовленного после ревью.

        Args:
            item: Объект с полем body и, опционально, полным набором path,
                side и line.

        Returns:
            Проверенное замечание для построчного или общего черновика.

        Raises:
            DraftError: Тело пустое либо координаты неполные или некорректные.
        """
        body = text(item, "body")
        if not body.strip():
            raise DraftError("Each finding needs a nonempty body.")
        if not any(key in item for key in ("path", "side", "line")):
            return cls(body)
        path, side, line = item.get("path"), item.get("side"), item.get("line")
        if (not isinstance(path, str) or not path or (side != "old" and side != "new")
                or type(line) is not int or line < 1):
            raise DraftError("Provide path, side (old/new) and a positive line together, or omit all three.")
        return cls(body, Location(path, "old" if side == "old" else "new", line))

    def general_body(self) -> str:
        """Возвращает текст общего черновика с исходной координатой, если она есть."""
        if self.location is None:
            return self.body
        path, side, line = self.location.path, self.location.side, self.location.line
        location = json.dumps(f"{path}:{line} ({side})", ensure_ascii=False)
        escaped = location.replace("`", "&#96;").replace("<", "&lt;")
        return f"> {escaped}\n\n{self.body}"


@dataclass(frozen=True)
class Anchor:
    """Координаты одной строки серверного diff с учётом переименования.

    Attributes:
        old_path: Путь файла до изменений.
        new_path: Путь файла после изменений.
        old_line: Номер строки до изменений; None для добавленной строки.
        new_line: Номер строки после изменений; None для удалённой строки.
    """

    old_path: str
    new_path: str
    old_line: int | None
    new_line: int | None


@dataclass(frozen=True)
class DiffFile:
    """Серверный патч одного файла с путями до и после изменений.

    Attributes:
        old_path: Путь на старой стороне diff.
        new_path: Путь на новой стороне diff.
        patch: Текст unified diff или None, если патч недоступен.
    """

    old_path: str
    new_path: str
    patch: str | None

    def anchors(self) -> list[Anchor]:
        """Пересчитывает строки unified diff в координаты исходных файлов.

        Заголовок каждого блока задаёт начальные номера строк и их число
        с обеих сторон. Добавление сдвигает только новый номер, удаление —
        только старый, строка контекста — оба.

        Returns:
            Координаты строк патча. Если патч отсутствует или блок обрезан,
            возвращает пустой список, чтобы не привязывать замечание наугад.
        """
        anchors: list[Anchor] = []
        old = new = old_left = new_left = 0
        for row in (self.patch or "").split("\n"):
            header = HUNK.match(row)
            if header:
                if old_left or new_left:
                    return []
                old, old_left, new, new_left = (int(header[i] or "1") for i in range(1, 5))
            elif old_left or new_left:
                if row.startswith("\\ No newline at end of file"):
                    continue
                if row[:1] not in {" ", "+", "-"}:
                    return []
                before, after = row[0] != "+", row[0] != "-"
                anchors.append(Anchor(self.old_path, self.new_path, old if before else None, new if after else None))
                old += before
                new += after
                old_left -= before
                new_left -= after
                if min(old_left, new_left) < 0:
                    return []
        return [] if old_left or new_left else anchors


@dataclass(frozen=True)
class DraftPlan:
    """Результат сопоставления замечаний с diff, ещё не записанный в API.

    Attributes:
        inline: Готовые тела построчных комментариев в формате платформы.
        general: Тексты замечаний, которые не привязаны к строке.
    """

    inline: list[JsonObject]
    general: list[str]

    def as_json(self) -> JsonObject:
        """Возвращает план в стабильном JSON-формате команды preview."""
        return {"inline": self.inline, "general": self.general}
