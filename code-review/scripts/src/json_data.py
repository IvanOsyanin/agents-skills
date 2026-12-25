"""Проверка JSON на границе ввода и API."""

from typing import cast

JsonObject = dict[str, object]


class DraftError(Exception):
    """Ошибка подготовки или записи черновиков, понятная пользователю CLI."""


def json_object(value: object, context: str) -> JsonObject:
    """Проверяет, что значение из JSON имеет форму объекта.

    Args:
        value: Значение, полученное после декодирования JSON.
        context: Название документа или поля для сообщения об ошибке.

    Returns:
        Словарь с полями объекта.

    Raises:
        DraftError: Значение не является объектом.
    """
    if not isinstance(value, dict):
        raise DraftError(f"Expected a JSON object for {context}.")
    # Keys of objects decoded by json.loads are always strings.
    return cast(JsonObject, value)


def json_objects(value: object, context: str) -> list[JsonObject]:
    """Проверяет, что значение из JSON — массив объектов.

    Args:
        value: Значение, полученное после декодирования JSON.
        context: Название массива для сообщения об ошибке.

    Returns:
        Объекты в исходном порядке.

    Raises:
        DraftError: Значение не является массивом или содержит не объект.
    """
    if not isinstance(value, list):
        raise DraftError(f"Expected a JSON array for {context}.")
    return [json_object(item, context) for item in cast(list[object], value)]


def text(obj: JsonObject, key: str) -> str:
    """Читает обязательное строковое поле объекта.

    Args:
        obj: Декодированный объект JSON.
        key: Имя поля.

    Returns:
        Строковое значение поля.

    Raises:
        DraftError: Поле отсутствует или не является строкой.
    """
    value = obj.get(key)
    if not isinstance(value, str):
        raise DraftError(f"Expected a string for {key}.")
    return value
