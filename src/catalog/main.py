import json
from dataclasses import asdict, dataclass
from types import MappingProxyType

from src.catalog import errors


def migrate_v1_to_v2(data: dict) -> dict:
    """Миграция из катлога 1-ой версии во 2-ую"""
    for item in data["items"]:
        item["country"] = "Unknown"

    data["format_version"] = 2

    return data


def serialize_v2(item: AviationPart) -> dict:
    """Преобразование объекта второй версии в первую"""
    data = asdict(item)
    data.pop("country")
    return data


def deserialize_v2(data: dict) -> AviationPart:
    """Преобразование объекта первой версии во вторую"""
    data["country"] = "Unknown"
    return AviationPart(**data)


def readJson(path: str) -> dict:
    """Чтение каталога из файла json"""
    try:
        with open(path, "r") as f:
            data = json.load(f)
        f.close()
        return data
    except (FileNotFoundError, json.JSONDecodeError, PermissionError, OSError):
        raise errors.DamagedFileError()


@dataclass
class AviationPart:
    item_id: str
    name: str
    category: str
    year: int
    material: str
    price: int
    country: str

    def __post_init__(self):

        if not isinstance(self.item_id, str):
            raise errors.InvalidEntityError("Item_id must be a string")
        if not isinstance(self.name, str):
            raise errors.InvalidEntityError("Name must be a string")
        if not isinstance(self.category, str):
            raise errors.InvalidEntityError("Category must be a string")
        if not isinstance(self.country, str):
            raise errors.InvalidEntityError("Category must be a string")

        if not isinstance(self.price, int):
            raise errors.InvalidEntityError("Price must be an integer")

        if not isinstance(self.year, int):
            raise errors.InvalidEntityError("Year must be an integer")

        if len(self.item_id) == 0:
            raise errors.InvalidEntityError("Empty item_id")
        if len(self.name) == 0:
            raise errors.InvalidEntityError("Empty name")
        if len(self.category) == 0:
            raise errors.InvalidEntityError("Empty category")
        if len(self.material) == 0:
            raise errors.InvalidEntityError("Empty material")
        if len(self.country) == 0:
            raise errors.InvalidEntityError("Empty country")


class Catalog:
    def __init__(self, format_version, path) -> None:
        self.path = path
        self.format_version = format_version

        data = readJson(path)

        if self.format_version != data["format_version"]:
            if data["format_version"] == 1:
                data = migrate_v1_to_v2(data)
            else:
                raise errors.InvalidVersionFormatError()

        self.history = []

        try:
            if self.format_version == 1:
                self.items = {
                    item["item_id"]: deserialize_v2(item) for item in data["items"]
                }
            else:
                self.items = {
                    item["item_id"]: AviationPart(**item) for item in data["items"]
                }
        except errors.InvalidEntityError as e:
            raise errors.DamagedFileError(str(e))

    @property
    def read_only(self) -> MappingProxyType:
        """Режим чтения"""
        return MappingProxyType(self.items)

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        return iter(self.items.values())

    def __contains__(self, item_id):
        return item_id in self.items

    def undo(self) -> None:
        """Отмена последней операции"""
        if len(self.history) == 0:
            return False

        operation = self.history.pop()

        if operation[0] == "add":
            self.remove(operation[1].item_id)

        elif operation[0] == "remove":
            self.add(operation[1])

    def get(self, item_id: str) -> AviationPart:
        """Поиск объекта по ID"""
        if item_id in self.items:
            return self.items[item_id]
        raise errors.ObjectNotFoundError()

    def add(self, item: AviationPart) -> None:
        """Добавление нового объекта"""
        if item.item_id in self.items:
            raise errors.DuplicateIDError()
        if not isinstance(item, AviationPart):
            raise errors.InvalidEntityError()
        self.items[item.item_id] = item
        with open(self.path, "w") as f:
            if self.format_version == 1:
                json.dump(
                    {
                        "format_version": self.format_version,
                        "items": [serialize_v2(item) for item in self.items.values()],
                    },
                    f,
                    ensure_ascii=False,
                    indent=4,
                )
            else:
                json.dump(
                    {
                        "format_version": self.format_version,
                        "items": [asdict(item) for item in self.items.values()],
                    },
                    f,
                    ensure_ascii=False,
                    indent=4,
                )
        f.close()
        self.history.append(("add", item))

    def remove(self, item_id: str) -> None:
        """Удаление объекта по ID"""
        if self.get(item_id):
            item = self.items.pop(item_id)
            with open(self.path, "w") as f:
                if self.format_version == 1:
                    json.dump(
                        {
                            "format_version": self.format_version,
                            "items": [
                                serialize_v2(item) for item in self.items.values()
                            ],
                        },
                        f,
                        ensure_ascii=False,
                        indent=4,
                    )
                else:
                    json.dump(
                        {
                            "format_version": self.format_version,
                            "items": [asdict(item) for item in self.items.values()],
                        },
                        f,
                        ensure_ascii=False,
                        indent=4,
                    )
            f.close()
            self.history.append(("remove", item))

    def find_by_category(self, category: str) -> list:
        """Поиск объекта по категории"""
        found_items = []
        for item in self.items.values():
            if item.category == category:
                found_items.append(item)
        if found_items:
            return found_items
        raise errors.ObjectNotFoundError()

    def find_by_name(self, name: str) -> list:
        """Поиск объекта по имени"""
        found_items = []
        for item in self.items.values():
            if item.name.lower() == name.lower():
                found_items.append(item)
        if found_items:
            return found_items
        raise errors.ObjectNotFoundError()


# print(readJson()["items"])
# item = AviationPart("B96FDG", "Wing", "Wings", 1987, "Iron", 5765763, "Russia")
# path = "catalog.json"
# catalog = Catalog(2, path)
# catalog.add(item)
# print(item)
# catalog.remove("B96FDG")
# print(catalog.add(item))
# catalog.add(item)
# catalog.remove("B96AA")
# catalog.undo()
# print(catalog.items)
# print(item)
