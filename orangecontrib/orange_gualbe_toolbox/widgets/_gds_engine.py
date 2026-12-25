# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.

"""Motor del widget Gualbe Datasets (sin Qt): el repositorio gualbe/datasets de GitHub.

Tres partes:

- El catálogo: la lista de archivos del repositorio (una sola petición a la API), que
  se convierte en carpetas y datasets. Si la API no responde se usa la última lista
  guardada o la copia que lleva el paquete. Los `catalogo.csv` del repositorio ponen
  título, tareas y etiquetas.
- El acceso a los archivos: descargas a una caché en disco con la clave de Git (el
  sha del contenido), y lectura por trozos, que permite ver una tabla grande, lo que hay
  dentro de un ZIP o unas cuantas imágenes sin bajar el archivo entero.
- La lectura: las tablas pasan por el motor de File Import Pro y los conjuntos de
  imágenes se convierten también en un `Loaded`, así que columnas, tipos, roles y vista
  previa funcionan igual con todo.
"""
import concurrent.futures
import csv
import gzip
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import struct
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from orangecontrib.orange_gualbe_toolbox.widgets import _fileimport as reader
from orangecontrib.orange_gualbe_toolbox.widgets._fileimport import (
    ATTRIBUTE, AUTO, CATEGORICAL, CLASS, DATE, META, NUMERIC, SKIP, TEXT, ColumnMeta,
    ImportFailure, Loaded, Options, Progress, format_int,
)

REPOSITORY = "gualbe/datasets"
BRANCH = "main"
USER_AGENT = "orange-gualbe-toolbox (Gualbe Datasets)"
SNAPSHOT = os.path.join(os.path.dirname(__file__), "gualbe_datasets.json.gz")
CATALOG_NAME = "catalogo.csv"
CATALOG_FORMAT = 1

TIMEOUT = 20
POLL = 0.05
MAX_DOWNLOAD_MB = 2000
MB = 1024 * 1024
BLOCK = 256 * 1024
CACHED_BLOCKS = 32
# Un archivo de texto mayor que esto se previsualiza leyendo solo su principio.
PARTIAL_BYTES = MB
BOOK_ROWS = 200
# Un ZIP más pequeño se baja entero: es más rápido que pedir trozos.
SMALL_ZIP = 3 * MB
MAX_CACHE_FILES = 2048 * MB
MAX_DOCUMENT = 512 * 1024
MAX_SHEET = 6 * MB
# En las tablas más anchas (expresión génica) la hoja «variables» tarda demasiado, y un
# recuento que solo toma dos valores sigue siendo un número, no una categoría.
WIDE_COLUMNS = 2000
MAX_THUMBNAILS = 24
THUMBNAIL_BUDGET = 12 * MB
PARALLEL = 6

TABLE, IMAGES, ARCHIVE = "table", "images", "archive"
KINDS = (TABLE, IMAGES, ARCHIVE)

TABLE_FORMATS = {
    ".csv": "csv", ".tsv": "tsv", ".tsv2": "tsv", ".tab": "tab", ".arff": "arff",
    ".xlsx": "xlsx", ".xlsm": "xlsx", ".xls": "xls", ".json": "json",
}
TEXT_FORMATS = ("csv", "tsv", "tab", "arff")
FORMAT_ORDER = ("csv", "tab", "tsv", "arff", "xlsx", "xls", "json")
COMPRESSIONS = (".gz", ".bz2", ".xz")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp")
DOCUMENTS = (".md", ".txt", ".pdf")
IGNORED_FOLDERS = ("META-INF", "__MACOSX")
IGNORED_FILES = ("LICENSE", "NOTICE")

IMAGE_NAME, IMAGE, SIZE, WIDTH, HEIGHT = "image name", "image", "size", "width", "height"
CATEGORY, GROUP = "category", "folder"
BY_FOLDER, NO_LABEL = "folder", "none"


class CatalogUnavailable(ImportFailure):
    """No se ha podido actualizar la lista de archivos del repositorio."""


class NoPartialRead(Exception):
    """No se puede leer por trozos (el servidor no lo admite o el archivo ha cambiado
    desde que se hizo la lista): hay que bajarlo entero."""


@dataclass(frozen=True)
class Server:
    """Direcciones del repositorio. Las pruebas usan un servidor local."""
    tree: str = (f"https://api.github.com/repos/{REPOSITORY}/git/trees/{BRANCH}"
                 "?recursive=1")
    raw: str = f"https://raw.githubusercontent.com/{REPOSITORY}/{BRANCH}/"
    web: str = f"https://github.com/{REPOSITORY}/"
    book: str = "https://gualbe.github.io/libro-datasets-orange/"

    def file_url(self, path):
        return self.raw + urllib.parse.quote(path)

    def page_url(self, path="", folder=False):
        if not path:
            return self.web
        kind = "tree" if folder else "blob"
        return f"{self.web}{kind}/{BRANCH}/{urllib.parse.quote(path)}"


GITHUB = Server()


@dataclass(frozen=True)
class Blob:
    path: str
    size: int
    sha: str

    @property
    def name(self):
        return self.path.rsplit("/", 1)[-1]

    @property
    def folder(self):
        return self.path.rpartition("/")[0]


def stage(progress, start, end):
    """El mismo progreso, pero avanzando solo entre `start` y `end`."""
    return Progress(report=lambda value: progress.update(start + value * (end - start) / 100),
                    is_cancelled=progress.is_cancelled, status=progress.status)


# ---------------------------------------------------------------------- red ----

def interruptible(function, progress):
    """Ejecuta una operación de red en un hilo aparte para poder cancelarla al momento."""
    outcome = {}

    def run():
        try:
            outcome["value"] = function()
        except BaseException as error:  # pylint: disable=broad-except
            outcome["error"] = error

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    while True:
        thread.join(POLL)
        if not thread.is_alive():
            break
        progress.check()
    if "error" in outcome:
        raise outcome["error"]
    return outcome["value"]


def _open(url, headers=None):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    # pylint: disable=protected-access
    return urllib.request.build_opener(reader._SafeRedirect).open(request, timeout=TIMEOUT)


def _failure(error):
    if isinstance(error, ImportFailure):
        return error
    if isinstance(error, urllib.error.HTTPError) and error.code == 404:
        return ImportFailure("El archivo ya no está en el repositorio. Pulsa «Actualizar» "
                             "para ver su contenido actual.")
    if isinstance(error, urllib.error.URLError) and not isinstance(error, urllib.error.HTTPError) \
            and not isinstance(error.reason, (TimeoutError, ImportFailure)):
        return ImportFailure("No se puede conectar con GitHub. Comprueba la conexión a "
                             f"Internet ({error.reason}).")
    return reader._network_failure(error, TIMEOUT)  # pylint: disable=protected-access


_NETWORK_ERRORS = (OSError, ValueError, http.client.HTTPException)


def fetch_bytes(url, progress, limit, headers=None):
    """Descarga algo pequeño a memoria. Devuelve (contenido, cabeceras)."""
    def run():
        with _open(url, headers) as response:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ImportFailure("El archivo es mayor de lo previsto.")
            return data, response.headers
    try:
        return interruptible(run, progress)
    except _NETWORK_ERRORS as error:
        if isinstance(error, urllib.error.HTTPError) and error.code == 304:
            raise
        raise _failure(error) from error


def _check_range(response, size):
    total = (response.headers.get("Content-Range") or "").rpartition("/")[2]
    if response.status != 206 or (total.isdigit() and int(total) != size):
        raise NoPartialRead()


class RemoteFile(io.RawIOBase):
    """Archivo del repositorio que se lee por trozos, sin descargarlo entero."""

    def __init__(self, url, size, progress):
        super().__init__()
        self.url = url
        self.size = size
        self.progress = progress
        self.position = 0
        self.requests = 0
        self.blocks = OrderedDict()

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=io.SEEK_SET):
        self.position = max(0, {io.SEEK_SET: 0, io.SEEK_CUR: self.position,
                                io.SEEK_END: self.size}[whence] + offset)
        return self.position

    def tell(self):
        return self.position

    def readinto(self, buffer):
        data = self.read_range(self.position, len(buffer))
        buffer[:len(data)] = data
        self.position += len(data)
        return len(data)

    def read_range(self, start, count):
        end = min(self.size, start + count)
        if start >= end:
            return b""
        first, last = start // BLOCK, (end - 1) // BLOCK
        missing = [index for index in range(first, last + 1) if index not in self.blocks]
        if missing:
            self._load(missing[0], missing[-1])
        data = b"".join(self.blocks[index] for index in range(first, last + 1))
        for index in range(first, last + 1):
            self.blocks.move_to_end(index)
        while len(self.blocks) > max(CACHED_BLOCKS, last - first + 1):
            self.blocks.popitem(last=False)
        return data[start - first * BLOCK:end - first * BLOCK]

    def _load(self, first, last):
        start, end = first * BLOCK, min(self.size, (last + 1) * BLOCK)

        def run():
            with _open(self.url, {"Range": f"bytes={start}-{end - 1}"}) as response:
                _check_range(response, self.size)
                return response.read()
        self.progress.check()
        try:
            data = interruptible(run, self.progress)
        except _NETWORK_ERRORS as error:
            raise _failure(error) from error
        if len(data) != end - start:
            raise ImportFailure("La descarga se ha cortado antes de terminar. Vuelve a "
                                "intentarlo.")
        self.requests += 1
        for index in range(first, last + 1):
            offset = (index - first) * BLOCK
            self.blocks[index] = data[offset:offset + BLOCK]


# ------------------------------------------------------------------- caché ----

def git_sha(path):
    """La clave que Git da a un archivo con este contenido."""
    digest = hashlib.sha1(b"blob %d\0" % os.path.getsize(path))
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(MB), b""):
            digest.update(block)
    return digest.hexdigest()


def _folder_size(path):
    total = 0
    for folder, _, names in os.walk(path):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(folder, name))
            except OSError:
                pass
    return total


class Cache:
    """Lo descargado, en disco. La clave es el sha: un archivo que cambia en el
    repositorio tiene otra clave, así que lo guardado nunca se queda anticuado."""

    def __init__(self, root):
        self.root = root

    def _path(self, *parts):
        return os.path.join(self.root, *parts)

    def work_folder(self):
        path = self._path("tmp")
        os.makedirs(path, exist_ok=True)
        return path

    def file_path(self, blob):
        return self._path("files", blob.sha, safe_name(blob.name))

    def has(self, blob):
        try:
            return os.path.getsize(self.file_path(blob)) == blob.size
        except OSError:
            return False

    def images_path(self, sha):
        return self._path("images", sha)

    def available(self):
        """Claves de lo que ya no hay que descargar."""
        found = set()
        for kind in ("files", "images"):
            try:
                found.update(os.listdir(self._path(kind)))
            except OSError:
                pass
        return found

    def fetch(self, blob, server, progress):
        """Devuelve (ruta, blob): el blob cambia si el archivo se ha actualizado."""
        target = self.file_path(blob)
        if self.has(blob):
            _touch(target)
            return target, blob
        progress.say(f"Descargando {blob.name} ({size_text(blob.size)})…")
        try:
            os.makedirs(self.work_folder(), exist_ok=True)
        except OSError as error:
            raise ImportFailure(f"No se puede escribir en la carpeta de descargas: {error}") \
                from error
        try:
            done = reader.download(server.file_url(blob.path), self.work_folder(),
                                   MAX_DOWNLOAD_MB, progress)
        except ImportFailure as failure:
            if "error 404" in str(failure):
                raise ImportFailure(
                    "El archivo ya no está en el repositorio. Pulsa «Actualizar» para ver "
                    "su contenido actual.") from failure
            if "No se puede conectar" in str(failure):
                raise ImportFailure("No se puede conectar con GitHub. Comprueba la conexión "
                                    "a Internet.") from failure
            raise
        sha = git_sha(done.path)
        if sha != blob.sha:
            blob = Blob(blob.path, done.size, sha)
            target = self.file_path(blob)
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(done.path, target)
        except OSError as error:
            _remove(done.path)
            raise ImportFailure(f"No se puede guardar lo descargado: {error}") from error
        self.prune(keep=blob.sha)
        return target, blob

    def forget(self, blob):
        shutil.rmtree(self._path("files", blob.sha), ignore_errors=True)

    def prune(self, keep=None, limit=MAX_CACHE_FILES):
        """Borra los archivos usados hace más tiempo y los temporales abandonados.

        Las imágenes no se tocan: los datos que ya han salido del widget apuntan a ellas."""
        entries = []
        self._drop_abandoned()
        try:
            shas = os.listdir(self._path("files"))
        except OSError:
            return
        for sha in shas:
            folder = self._path("files", sha)
            try:
                names = os.listdir(folder)
                used = max((os.path.getmtime(os.path.join(folder, n)) for n in names), default=0)
            except OSError:
                continue
            entries.append((used, sha, _folder_size(folder)))
        total = sum(size for _, _, size in entries)
        for _, sha, size in sorted(entries):
            if total <= limit:
                break
            if sha != keep:
                shutil.rmtree(self._path("files", sha), ignore_errors=True)
                total -= size

    def _drop_abandoned(self, age=86400):
        """Lo que dejó a medias un Orange que se cerró de golpe."""
        folder = self._path("tmp")
        try:
            for name in os.listdir(folder):
                path = os.path.join(folder, name)
                if time.time() - os.path.getmtime(path) > age:
                    if os.path.isdir(path):
                        shutil.rmtree(path, ignore_errors=True)
                    else:
                        _remove(path)
        except OSError:
            pass

    def size(self):
        return _folder_size(self.root)

    def clear(self):
        for kind in ("files", "images", "index", "book", "tmp"):
            shutil.rmtree(self._path(kind), ignore_errors=True)

    def read_json(self, name):
        try:
            with open(self._path(name), encoding="utf-8") as stream:
                value = json.load(stream)
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def write_json(self, name, value):
        try:
            os.makedirs(os.path.dirname(self._path(name)), exist_ok=True)
            handle, path = tempfile.mkstemp(dir=self.work_folder(), suffix=".json")
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(value, stream, ensure_ascii=False)
            os.replace(path, self._path(name))
        except OSError:
            pass  # sin caché el widget funciona igual, solo que vuelve a preguntar


def _touch(path):
    try:
        os.utime(path)
    except OSError:
        pass


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


_RESERVED = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.I)


def safe_name(name):
    """Un nombre de archivo válido en cualquier sistema."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).rstrip(" .") or "_"
    return f"_{name}" if _RESERVED.match(name) else name


def size_text(size):
    if size < 1024:
        return f"{size} B"
    if size < MB:
        return f"{format_int(round(size / 1024))} KB"
    if size < 1024 * MB:
        value = size / MB
        return f"{value:.1f} MB".replace(".", ",") if value < 10 else f"{round(value)} MB"
    return f"{size / (1024 * MB):.1f} GB".replace(".", ",")


# ---------------------------------------------------------------- catálogo ----

@dataclass(frozen=True)
class File:
    """Un archivo de un dataset. `label` es lo que ve el usuario en «Formato»."""
    blob: Blob
    format: str
    label: str

    @property
    def zipped(self):
        return self.blob.name.lower().endswith(".zip")


@dataclass
class Entry:
    """Lo que dice un `catalogo.csv` de un dataset."""
    folder: str
    title: str
    files: List[str]
    tasks: List[str]
    tags: List[str]
    rows: str = ""
    columns: str = ""
    targets: List[str] = field(default_factory=list)
    slug: str = ""
    notes: str = ""
    origin: str = ""


@dataclass
class Dataset:
    key: str
    folder: str
    name: str
    kind: str
    files: List[File]
    entry: Optional[Entry] = None
    tasks: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    images: List[Blob] = field(default_factory=list)
    summary: Optional[dict] = None

    @property
    def title(self):
        return self.entry.title if self.entry is not None else self.name

    @property
    def size(self):
        if self.images:
            return sum(blob.size for blob in self.images)
        return self.files[0].blob.size if self.files else 0

    @property
    def shape(self):
        """«150 × 5», si lo dice el catálogo para este archivo."""
        entry = self.entry
        if entry is None or not entry.rows or self.name not in (entry.slug, _only_stem(entry)):
            return ""
        return f"{_thousands(entry.rows)} × {_thousands(entry.columns)}"

    def matches(self, words):
        text = _plain(" ".join([self.title, self.key, *self.tasks, *self.tags,
                                *(item.label for item in self.files)]))
        return all(word in text for word in words)


def _only_stem(entry):
    stems = {split_name(name)[0] for name in entry.files
             if split_name(name)[1] in TABLE_FORMATS}
    return stems.pop() if len(stems) == 1 else None


def _thousands(text):
    return format_int(int(text)) if text.isdigit() else text


@dataclass
class Folder:
    path: str
    children: List["Folder"] = field(default_factory=list)
    datasets: List[Dataset] = field(default_factory=list)
    documents: List[Blob] = field(default_factory=list)
    inline: bool = False

    @property
    def name(self):
        return self.path.rsplit("/", 1)[-1]

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()

    def all_datasets(self):
        return [dataset for folder in self.walk() for dataset in folder.datasets]

    def shown_datasets(self):
        """Los suyos y los de las subcarpetas que solo envuelven un dataset."""
        found = list(self.datasets)
        for child in self.children:
            if child.inline:
                found.extend(child.datasets)
        return sorted(found, key=lambda dataset: _natural(dataset.name))

    def shown_folders(self):
        return [child for child in self.children if not child.inline]


@dataclass
class Catalog:
    root: Folder
    folders: Dict[str, Folder]
    datasets: Dict[str, Dataset]
    files: Dict[str, Blob]
    date: str = ""
    origin: str = ""
    tutorials: Dict[str, str] = field(default_factory=dict)  # dataset → ficha del libro

    @property
    def size(self):
        return sum(blob.size for blob in self.files.values())

    def link_book(self, slugs):
        """Asocia cada dataset con su ficha, si la tiene."""
        slugs = set(slugs)
        self.tutorials = {}
        for key, dataset in self.datasets.items():
            entry = dataset.entry
            if entry is not None:
                slug = entry.slug or entry.folder.rsplit("/", 1)[-1]
                if slug in slugs:
                    self.tutorials[key] = slug
        return self

    def only(self, keys):
        """El mismo catálogo, solo con estos datasets y sus carpetas."""
        datasets = {key: item for key, item in self.datasets.items() if key in keys}
        folders = {}

        def copy(folder):
            children = [child for child in map(copy, folder.children) if child is not None]
            own = [item for item in folder.datasets if item.key in datasets]
            if not children and not own and folder.path:
                return None
            folders[folder.path] = Folder(folder.path, children, own, folder.documents,
                                          folder.inline)
            return folders[folder.path]
        root = copy(self.root)
        return Catalog(root, folders, datasets, self.files, self.date, self.origin, self.tutorials)

    def dataset_of(self, path):
        """El dataset al que pertenece un archivo del repositorio."""
        for dataset in self.datasets.values():
            if any(item.blob.path == path for item in dataset.files) or \
                    any(blob.path == path for blob in dataset.images):
                return dataset
        return None


def split_name(name):
    """('iris', '.csv', '.zip') de «iris.csv.zip»; ('fotos', '.zip', '') de «fotos.zip»."""
    base, extension = os.path.splitext(name)
    extension = extension.lower()
    if extension in COMPRESSIONS + (".zip",):
        inner, second = os.path.splitext(base)
        if second.lower() in TABLE_FORMATS:
            return inner, second.lower(), extension
    return base, extension, ""


def _plain(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in text if not unicodedata.combining(char))


def _natural(text):
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", _plain(text))]


def parse_catalog_csv(text, folder):
    """Las filas de un `catalogo.csv`; una columna que falte no es un error."""
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not {"carpeta", "titulo", "ficheros"} <= set(rows.fieldnames or ()):
        return []

    def split(value):
        return [part.strip() for part in (value or "").split(";") if part.strip()]

    entries = []
    for row in rows:
        path = "/".join(part for part in (folder, (row["carpeta"] or "").strip("/ ")) if part)
        entries.append(Entry(
            folder=path, title=(row["titulo"] or "").strip() or path.rsplit("/", 1)[-1],
            files=split(row["ficheros"]), tasks=split(row.get("tareas")),
            tags=split(row.get("etiquetas")), rows=(row.get("filas") or "").strip(),
            columns=(row.get("columnas") or "").strip(), targets=split(row.get("objetivo")),
            slug=(row.get("slug") or "").strip(), notes=(row.get("notas") or "").strip(),
            origin=(row.get("url_original") or "").strip()))
    return entries


_GUESSES = (
    (re.compile(r"clas{1,2}if"), "Clasificación"),
    (re.compile(r"regres|(^|[/._\- ])reg[._\-]"), "Regresión"),
    (re.compile(r"forecast|series[_ ]temporales|time ?series"),
     "Predicción de series temporales"),
)


def _guess_tasks(path):
    """Fuera del catálogo, la tarea se deduce del nombre de las carpetas."""
    plain = _plain(path)
    return [task for pattern, task in _GUESSES if pattern.search(plain)][:1]


def _ignored(blob):
    parts = blob.path.split("/")
    return any(part.startswith(".") or part in IGNORED_FOLDERS for part in parts) \
        or parts[-1] in IGNORED_FILES or not blob.size


def _archive_kind(name, summary):
    if summary is not None:
        return IMAGES if summary["images"] else ARCHIVE
    return IMAGES if re.search(r"image|imagen|foto|photo", _plain(name)) else ARCHIVE


def build_catalog(blobs, catalog_texts=None, summaries=None, date="", origin=""):
    """Convierte la lista de archivos en carpetas y datasets."""
    summaries = summaries or {}
    visible = [blob for blob in blobs if not _ignored(blob)]
    entries = {}
    for path, text in (catalog_texts or {}).items():
        for entry in parse_catalog_csv(text, path.rpartition("/")[0]):
            for name in entry.files:
                entries[f"{entry.folder}/{name}"] = entry

    folders = {"": Folder("")}

    def folder_for(path):
        if path not in folders:
            folders[path] = Folder(path)
            folder_for(path.rpartition("/")[0]).children.append(folders[path])
        return folders[path]

    datasets = {}
    loose = {}
    for blob in visible:
        stem, extension, packed = split_name(blob.name)
        if extension in DOCUMENTS:
            folder_for(blob.folder).documents.append(blob)
        elif extension in IMAGE_EXTENSIONS:
            loose.setdefault(blob.folder, []).append(blob)
        elif extension in TABLE_FORMATS:
            label = extension[1:].upper() + (f" ({packed[1:].upper()})" if packed else "")
            key = f"{blob.folder}/{stem}".lstrip("/")
            dataset = datasets.get(key)
            if dataset is None:
                dataset = datasets[key] = Dataset(key, blob.folder, stem, TABLE, [])
            dataset.files.append(File(blob, TABLE_FORMATS[extension], label))
        elif extension == ".zip":
            summary = summaries.get(blob.sha)
            datasets[blob.path] = Dataset(
                blob.path, blob.folder, stem, _archive_kind(blob.path, summary),
                [File(blob, "zip", "ZIP")], summary=summary)
    for path, images in _loose_image_sets(loose).items():
        key = f"{path}/"
        datasets[key] = Dataset(key, path.rpartition("/")[0], path.rsplit("/", 1)[-1] or "imágenes",
                                IMAGES, [], images=images)

    for dataset in datasets.values():
        dataset.files.sort(key=lambda item: (
            FORMAT_ORDER.index(item.format) if item.format in FORMAT_ORDER else 99,
            item.blob.path))
        dataset.entry = next((entries[item.blob.path] for item in dataset.files
                              if item.blob.path in entries), None)
        if dataset.entry is not None:
            dataset.tasks = list(dataset.entry.tasks)
            dataset.tags = list(dataset.entry.tags)
        else:
            dataset.tasks = _guess_tasks(dataset.key)
        folder_for(dataset.folder).datasets.append(dataset)

    root = folders[""]
    for folder in list(folders.values()):
        folder.children.sort(key=lambda child: _natural(child.name))
        folder.datasets.sort(key=lambda dataset: _natural(dataset.name))
        same_entry = folder.datasets and folder.datasets[0].entry is not None and \
            all(dataset.entry is folder.datasets[0].entry for dataset in folder.datasets)
        folder.inline = bool(folder.path) and not folder.children and \
            (bool(same_entry) or len(folder.datasets) == 1)
    _drop_empty(root, folders)
    return Catalog(root, folders, datasets, {blob.path: blob for blob in visible}, date, origin)


def _loose_image_sets(loose):
    """Junta las carpetas de imágenes sueltas que cuelgan de una misma carpeta.

    «fotos/gatos/1.jpg» y «fotos/perros/1.jpg» son un solo conjunto, «fotos», con dos
    categorías; si en la carpeta solo hay una subcarpeta con imágenes, es esa.
    """
    siblings = Counter(path.rpartition("/")[0] for path in loose if "/" in path)
    result = {}
    for path, images in loose.items():
        parent = path.rpartition("/")[0]
        home = parent if parent and siblings[parent] > 1 else path
        result.setdefault(home, []).extend(images)
    return result


def _drop_empty(folder, folders):
    for child in list(folder.children):
        _drop_empty(child, folders)
        if not child.children and not child.datasets and not child.documents:
            folder.children.remove(child)
            folders.pop(child.path, None)


def _payload_blobs(payload):
    return [Blob(str(path), int(size), str(sha)) for path, size, sha in payload["files"]]


def _payload_catalog(payload, zips, origin):
    try:
        return build_catalog(_payload_blobs(payload), payload.get("catalogs"),
                             {**payload.get("zips", {}), **zips}, payload.get("date", ""), origin)
    except (KeyError, TypeError, ValueError):
        return None


def read_snapshot(path=SNAPSHOT):
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, ValueError, EOFError):
        return None


def _book_slugs(cache, embedded):
    """Las fichas del libro según la última consulta o, si no la hay, según el paquete."""
    for slugs in (cache.read_json("book.json").get("slugs"), (embedded or {}).get("book")):
        if isinstance(slugs, list) and slugs:
            return [str(slug) for slug in slugs]
    return []


def stored_catalog(cache, snapshot=SNAPSHOT):
    """El último catálogo guardado o, si no hay, el que lleva el paquete."""
    embedded = read_snapshot(snapshot)
    return _stored_catalog(cache, embedded).link_book(_book_slugs(cache, embedded))


def _stored_catalog(cache, embedded):
    zips = dict((embedded or {}).get("zips", {}))
    zips.update(cache.read_json("zips.json"))
    saved = cache.read_json("catalog.json")
    if saved.get("format") == CATALOG_FORMAT:
        catalog = _payload_catalog(saved, zips, "saved")
        if catalog is not None and catalog.datasets:
            return catalog
    if embedded is not None:
        catalog = _payload_catalog(embedded, zips, "embedded")
        if catalog is not None:
            return catalog
    return build_catalog([], origin="empty")


def _http_date(value):
    try:
        stamp = time.strptime(value, "%a, %d %b %Y %H:%M:%S %Z")
        return time.strftime("%Y-%m-%d", stamp)
    except (TypeError, ValueError):
        return ""


def fetch_payload(server, progress, known=None):
    """Pide a GitHub la lista de archivos. Devuelve None si no ha cambiado.

    La API admite 60 peticiones por hora y por red sin identificarse; las que
    responden «sin cambios» (ETag) no gastan ninguna.
    """
    known = known or {}
    headers = {"Accept": "application/vnd.github+json"}
    if known.get("etag"):
        headers["If-None-Match"] = known["etag"]
    try:
        data, response = fetch_bytes(server.tree, progress, 64 * MB, headers)
        tree = json.loads(data)
        blobs = [Blob(item["path"], int(item.get("size", 0)), item["sha"])
                 for item in tree["tree"] if item.get("type") == "blob"]
    except urllib.error.HTTPError:  # 304: fetch_bytes traduce todos los demás
        return None
    except ImportFailure as failure:
        cause = failure.__cause__
        if isinstance(cause, urllib.error.HTTPError) and cause.code in (403, 429):
            raise CatalogUnavailable(_limit_message(cause.headers)) from failure
        raise CatalogUnavailable(str(failure)) from failure
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise CatalogUnavailable("GitHub ha devuelto una respuesta que no se "
                                 "entiende.") from error
    if not blobs:
        raise CatalogUnavailable("GitHub dice que el repositorio está vacío.")
    previous = {path: sha for path, _, sha in known.get("files", ())}
    texts = {}
    for blob in blobs:
        if blob.name != CATALOG_NAME or blob.size > 8 * MB:
            continue
        old = known.get("catalogs", {}).get(blob.path)
        if old is not None and previous.get(blob.path) == blob.sha:
            texts[blob.path] = old
            continue
        try:
            text, _ = fetch_bytes(server.file_url(blob.path), progress, 8 * MB)
            texts[blob.path] = text.decode("utf-8-sig", "replace")
        except ImportFailure:
            if old is not None:
                texts[blob.path] = old
    return {"format": CATALOG_FORMAT, "etag": response.get("ETag", ""),
            "date": _http_date(response.get("Last-Modified")),
            "files": [[blob.path, blob.size, blob.sha] for blob in blobs],
            "catalogs": texts, "truncated": bool(tree.get("truncated"))}


def _limit_message(headers):
    wait = ""
    try:
        minutes = max(1, round((int(headers.get("X-RateLimit-Reset")) - time.time()) / 60))
        wait = f" Podrás actualizarla dentro de {minutes} minuto{'s' if minutes > 1 else ''}."
    except (TypeError, ValueError):
        pass
    return ("GitHub ha limitado las consultas desde esta red. Se usa la lista de datasets "
            f"guardada, y las descargas siguen funcionando.{wait}")


def refresh_catalog(server, cache, progress):
    """Actualiza el catálogo. Devuelve el nuevo, o None si no ha cambiado nada."""
    saved = cache.read_json("catalog.json")
    if saved.get("format") != CATALOG_FORMAT:
        saved = {}
    embedded = read_snapshot()
    payload = fetch_payload(server, progress, saved)
    before = _book_slugs(cache, embedded)
    slugs = _refresh_book(server, cache, progress) or before
    changed = payload is not None
    payload = payload if changed else saved
    payload["checked"] = time.time()
    cache.write_json("catalog.json", payload)
    if not changed and slugs == before:
        return None
    zips = dict((embedded or {}).get("zips", {}))
    zips.update(cache.read_json("zips.json"))
    catalog = _payload_catalog(payload, zips, "online")
    return catalog.link_book(slugs) if catalog is not None else None


def _refresh_book(server, cache, progress):
    """Las fichas que tiene ahora el libro; si no responde, valen las que ya se conocían."""
    # pylint: disable=import-outside-toplevel,cyclic-import
    from orangecontrib.orange_gualbe_toolbox.widgets import _gds_book as book
    try:
        slugs = book.fetch_slugs(server, progress)
    except ImportFailure:
        return None
    if slugs:
        cache.write_json("book.json", {"slugs": slugs})
    return slugs


# --------------------------------------------------------------------- ZIP ----

@dataclass(frozen=True)
class Picture:
    """Una imagen de un conjunto: dónde está y qué le corresponde."""
    source: str          # nombre dentro del ZIP o ruta en el repositorio
    path: str            # ruta relativa a la carpeta común
    size: int
    category: str = ""
    group: str = ""

    @property
    def stem(self):
        return os.path.splitext(self.path.rsplit("/", 1)[-1])[0]


@dataclass
class Archive:
    pictures: List[Picture]
    tables: List[tuple]        # (nombre, tamaño)

    def to_dict(self):
        return {"pictures": [[item.source, item.path, item.size, item.category, item.group]
                             for item in self.pictures], "tables": self.tables}

    @classmethod
    def from_dict(cls, value):
        """El índice guardado, o None si no tiene la forma esperada."""
        try:
            return cls([Picture(*item) for item in value["pictures"]],
                       [(str(name), int(size)) for name, size in value["tables"]])
        except (KeyError, TypeError, ValueError):
            return None

    def summary(self):
        return {"images": len(self.pictures), "tables": len(self.tables),
                "categories": len({item.category for item in self.pictures if item.category}),
                "bytes": sum(size for _, size in self.tables)}


def _junk(name):
    parts = name.split("/")
    return name.endswith("/") or any(part.startswith(".") or part in IGNORED_FOLDERS
                                     for part in parts if part)


def _member_name(info):
    """Muchos ZIP hechos en Mac llevan los nombres en UTF-8 sin decirlo."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("utf-8")
    except UnicodeError:
        return info.filename


def label_pictures(sources):
    """Deduce la categoría de cada imagen a partir de sus carpetas.

    `sources` son parejas (origen, ruta, tamaño). Se quitan las carpetas comunes a todas.
    El nivel de las categorías es el que tiene más imágenes: en «Train/gatos/1.jpg», la
    categoría es «gatos» y el grupo, «Train».
    """
    split = [[safe_name(part) for part in path.replace("\\", "/").split("/")
              if part not in ("", ".", "..")] or ["_"] for _, path, _ in sources]
    common = 0
    if split:
        shortest = min(len(parts) for parts in split) - 1
        while common < shortest and len({parts[common] for parts in split}) == 1:
            common += 1
    levels = Counter(len(parts) - 1 - common for parts in split)
    level = max(levels, key=lambda depth: (levels[depth], depth)) if levels else 0
    pictures = []
    used = set()
    for (source, _, size), parts in zip(sources, split):
        folders = parts[common:-1]
        category = folders[level - 1] if level and len(folders) >= level else ""
        group = "/".join(folders[:level - 1] if len(folders) >= level else folders) if level else ""
        path = "/".join(parts[common:])
        base, extension = os.path.splitext(path)
        number = 2
        while path.lower() in used:  # hay discos que no distinguen mayúsculas
            path = f"{base} ({number}){extension}"
            number += 1
        used.add(path.lower())
        pictures.append(Picture(source, path, size, category, group))
    pictures.sort(key=lambda item: _natural(item.path))
    return pictures


def open_zip(stream):
    try:
        return zipfile.ZipFile(stream)
    except (zipfile.BadZipFile, ValueError, NotImplementedError) as error:
        raise ImportFailure(f"El archivo ZIP está dañado: {error}") from error


def read_archive(archive):
    """Lo que hay dentro de un ZIP abierto, sin lo que añade macOS."""
    images, tables = [], []
    for info in archive.infolist():
        name = _member_name(info)
        if _junk(name) or not info.file_size:
            continue
        extension = split_name(name.rsplit("/", 1)[-1])[1]
        if extension in IMAGE_EXTENSIONS:
            images.append((info.filename, name, info.file_size))
        elif extension in TABLE_FORMATS:
            tables.append((info.filename, info.file_size))
    tables.sort(key=lambda item: _natural(item[0]))
    return Archive(label_pictures(images), tables)


def _open_blob(blob, server, cache, progress, small=SMALL_ZIP):
    """Un objeto con read() y seek(): el archivo de la caché o el remoto por trozos."""
    if cache.has(blob) or blob.size <= small:
        path, _ = cache.fetch(blob, server, progress)
        return open(path, "rb")
    return io.BufferedReader(RemoteFile(server.file_url(blob.path), blob.size, progress), BLOCK)


def _read_member(archive, name, limit):
    """Hasta `limit` bytes de un miembro del ZIP."""
    try:
        with archive.open(name) as stream:
            pieces, total = [], 0
            while total < limit:
                piece = stream.read(min(BLOCK, limit - total))
                if not piece:
                    break
                pieces.append(piece)
                total += len(piece)
            return b"".join(pieces)
    except RuntimeError as error:  # así avisa zipfile de una contraseña
        raise ImportFailure("El ZIP está protegido con contraseña.") from error
    except (zipfile.BadZipFile, NotImplementedError, EOFError, KeyError) as error:
        raise ImportFailure(f"El archivo ZIP está dañado: {error}") from error
    except OSError as error:
        raise ImportFailure(f"No se puede leer el ZIP: {error}") from error


# ------------------------------------------------------- fichas de los XLSX ----

@dataclass
class Declaration:
    """Lo que el autor dice de cada columna (hojas «variables» y «ficha»)."""
    columns: Dict[str, dict] = field(default_factory=dict)
    card: List[tuple] = field(default_factory=list)
    failed: bool = False


_DECLARED_TYPES = {"numerica": NUMERIC, "categorica": CATEGORICAL, "texto": TEXT}
_DECLARED_ROLES = {"atributo": ATTRIBUTE, "objetivo": CLASS, "clase": CLASS, "meta": META,
                   "ignorada": SKIP}


def _declared_type(text):
    plain = _plain(text)
    if plain.startswith(("fecha", "tiempo", "temporal", "hora")):
        return DATE
    return _DECLARED_TYPES.get(plain.split(" ")[0] if plain else "")


def read_declaration(stream):
    """Lee las hojas «variables» y «ficha» de un XLSX del repositorio, si las tiene."""
    import openpyxl  # lazy: tarda en importarse
    result = Declaration()
    with zipfile.ZipFile(stream) as archive:
        # Las cadenas compartidas se leen enteras: con un libro enorme no compensa.
        shared = [item.file_size for item in archive.infolist()
                  if item.filename.endswith("sharedStrings.xml")]
        if shared and shared[0] > MAX_SHEET:
            return result
    stream.seek(0)
    book = openpyxl.load_workbook(stream, read_only=True, data_only=True)
    try:
        if "variables" in book.sheetnames:
            rows = book["variables"].iter_rows(values_only=True)
            header = [_plain(str(cell or "")) for cell in next(rows, ())]
            place = {key: next((i for i, text in enumerate(header) if text.startswith(key)), None)
                     for key in ("columna", "tipo", "rol", "valores", "significado")}
            for row in rows if place["columna"] is not None else ():
                def cell(key, row=row):
                    index = place[key]
                    value = row[index] if index is not None and index < len(row) else None
                    return "" if value is None else str(value).strip()
                if cell("columna"):
                    result.columns[cell("columna")] = {
                        "type": _declared_type(cell("tipo")),
                        "role": _DECLARED_ROLES.get(_plain(cell("rol"))),
                        "values": cell("valores"), "meaning": cell("significado")}
        if "ficha" in book.sheetnames:
            for row in book["ficha"].iter_rows(values_only=True):
                if len(row) >= 2 and row[0] and row[1]:
                    result.card.append((str(row[0]).strip(), str(row[1]).strip()))
    finally:
        book.close()
    return result


def dataset_declaration(dataset, server, cache, progress):
    """La ficha de un dataset del catálogo. Si algo falla, no hay ficha y ya está."""
    if dataset.entry is None:
        return Declaration()
    book = next((item.blob for item in dataset.files
                 if item.format == "xlsx" and not item.zipped), None)
    if book is None:
        return Declaration()
    saved = cache.read_json(f"index/{book.sha}.ficha.json")
    if isinstance(saved.get("columns"), dict) and isinstance(saved.get("card"), list):
        return Declaration(saved["columns"], [tuple(item) for item in saved["card"]])
    try:
        with _open_blob(book, server, cache, progress, small=BLOCK) as stream:
            result = read_declaration(stream)
    except reader.ImportCancelled:
        raise
    except Exception:  # pylint: disable=broad-except
        # La ficha es una ayuda: un libro raro o un corte no debe impedir ver los datos.
        return Declaration(failed=True)
    # Guardada, un workflow se abre sin conexión con los mismos tipos y roles.
    cache.write_json(f"index/{book.sha}.ficha.json",
                     {"columns": result.columns, "card": result.card})
    return result


def _split_declared(text, known):
    """Los valores declarados, si explican todos los que hay en los datos."""
    values = [part.strip() for part in text.split(",") if part.strip()]
    if len(values) == len(set(values)) and known <= set(values):
        return tuple(values)
    return None


def _labels(series):
    return {reader.format_number(value) if isinstance(value, (int, float, np.number))
            and not isinstance(value, bool) else str(value) for value in series.dropna().unique()}


def _fits(kind, meta, series, loaded):
    """Si los datos admiten el tipo declarado sin perder valores."""
    if kind in (None, meta.type):
        return kind is not None
    if kind in (TEXT, CATEGORICAL):
        return True
    choice = reader.ColumnChoice(meta.name, kind, meta.role)
    sample = Loaded(series.dropna().iloc[:500].to_frame(), [], loaded.format, [], "",
                    decimal=loaded.decimal, thousands=loaded.thousands)
    if not len(sample.frame):
        return True
    probe = ColumnMeta(0, meta.source, meta.name, kind, meta.role)
    cells = reader.preview_column(sample, probe, choice, 500)
    return sum(1 for cell in cells if cell) >= 0.95 * len(cells)


def apply_declaration(loaded, declaration, entry):
    """Pone a cada columna el tipo y el rol que dice la ficha o el catálogo."""
    by_name = {name.strip(): item for name, item in declaration.columns.items()}
    targets = {name.strip() for name in entry.targets} if entry is not None else set()
    tasks = " ".join(entry.tasks) if entry is not None else ""
    found_target = False
    for meta in loaded.columns:
        item = by_name.get(meta.source.strip())
        series = loaded.frame.iloc[:, meta.index]
        if item is not None:
            if _fits(item["type"], meta, series, loaded):
                meta.type = item["type"]
            if item["role"] is not None:
                meta.role = item["role"]
            if meta.type == CATEGORICAL and item["values"] and meta.declared_values is None:
                meta.declared_values = _split_declared(item["values"], _labels(series))
        elif not by_name and meta.source.strip() in targets:
            meta.role = CLASS
            if meta.type == NUMERIC and "Clasificación" in tasks and "Regresión" not in tasks \
                    and meta.n_unique <= reader.MAX_AUTO_CATEGORIES:
                meta.type = CATEGORICAL
        if meta.type == TEXT and meta.role in (ATTRIBUTE, CLASS):
            meta.role = META
        found_target |= meta.role == CLASS
    if not found_target and not by_name:
        return
    if by_name or targets:
        # Lo declarado manda sobre la columna «class» que propone el lector.
        for meta in loaded.columns:
            name = meta.source.strip()
            declared = by_name.get(name, {}).get("role") == CLASS or \
                (not by_name and name in targets)
            if meta.role == CLASS and not declared and (by_name.get(name) or not by_name):
                meta.role = ATTRIBUTE


# ------------------------------------------------------------------- JSON ----

_NOT_A_TABLE = ("Este JSON no es una tabla (una lista de registros), sino {}. No se puede "
                "convertir en filas y columnas.")


def read_json(path, name, limit=None):
    """Un JSON con una lista de registros, o con una lista por columna."""
    try:
        with open(path, "rb") as stream:
            value = json.loads(stream.read().decode("utf-8-sig"))
    except UnicodeDecodeError as error:
        raise ImportFailure("El archivo JSON no está en UTF-8.") from error
    except (ValueError, RecursionError) as error:
        raise ImportFailure(f"El archivo JSON está mal formado: {error}") from error
    except OSError as error:
        raise ImportFailure(f"No se puede leer el archivo: {error}") from error
    if isinstance(value, dict):
        if value.get("type") in ("Topology", "FeatureCollection"):
            raise ImportFailure(_NOT_A_TABLE.format("un mapa"))
        lists = {key: item for key, item in value.items() if isinstance(item, list)}
        records = [item for item in lists.values() if item and isinstance(item[0], dict)]
        if len(lists) == len(value) and lists and len({len(v) for v in lists.values()}) == 1 \
                and not records:
            value = [dict(zip(lists, row)) for row in zip(*lists.values())]
        elif len(records) == 1:
            value = records[0]
        else:
            raise ImportFailure(_NOT_A_TABLE.format("un objeto con otra estructura"))
    if not isinstance(value, list) or not value:
        raise ImportFailure(_NOT_A_TABLE.format("un valor suelto o una lista vacía"))
    value = value[:limit] if limit else value
    if not all(isinstance(row, dict) for row in value):
        if any(isinstance(row, (dict, list)) for row in value):
            raise ImportFailure(_NOT_A_TABLE.format("una lista de listas"))
        value = [{"valor": row} for row in value]
    names = list(OrderedDict.fromkeys(str(key) for row in value for key in row))
    columns = OrderedDict()
    for index, key in enumerate(names):
        cells = [row.get(key) for row in value]
        cells = [json.dumps(cell, ensure_ascii=False) if isinstance(cell, (dict, list)) else
                 (None if cell == "" else cell) for cell in cells]
        columns[f"c{index}"] = pd.Series(cells, dtype=object)
    if not columns:
        raise ImportFailure(_NOT_A_TABLE.format("una lista de objetos vacíos"))
    frame = pd.DataFrame(columns).infer_objects()
    metas = reader.build_columns(frame, names, {}, ".", None, AUTO)
    return Loaded(frame, metas, "json", [], name, encoding="utf-8", header_row=1,
                  complete=limit is None)


# ------------------------------------------------------------------ tablas ----

@dataclass
class Request:
    """Qué hay que leer: un archivo de un dataset y, si es un ZIP, qué parte."""
    dataset: Dataset
    file: Optional[File]
    member: str = ""                    # "" = lo primero que haya; "*" = las imágenes
    options: Options = field(default_factory=Options)
    label: str = ""                     # BY_FOLDER, NO_LABEL o la ruta de una tabla
    per_class: int = 0
    catalog: Optional[Catalog] = None


@dataclass
class Content:
    """Lo leído. `pictures` y `archive` solo en conjuntos de imágenes y ZIP."""
    loaded: Loaded
    declaration: Declaration
    member: str = ""
    archive: Optional[Archive] = None
    pictures: List[Picture] = field(default_factory=list)
    label: str = ""
    labels: List[tuple] = field(default_factory=list)
    folder: str = ""                    # dónde están las imágenes ya extraídas
    blob: Optional[Blob] = None
    partial: bool = False
    unpacked: int = 0


PICTURES = "*"


def _stem_name(name):
    return split_name(name.rsplit("/", 1)[-1])[0]


def _cut_partial(data, complete):
    """Quita la última línea de un trozo, que casi seguro está cortada."""
    if complete:
        return data
    cut = data.rfind(b"\n")
    return data[:cut + 1] if cut > 0 else b""


def _write_temporary(data, cache, name):
    extension = os.path.splitext(name)[1].lower()
    handle, path = tempfile.mkstemp(dir=cache.work_folder(), suffix=extension)
    with os.fdopen(handle, "wb") as stream:
        stream.write(data)
    return path


def _reader_options(options, item_format, name):
    options = Options.from_dict(options.to_dict())
    if split_name(name.rsplit("/", 1)[-1])[1] not in reader._EXTENSION_FORMAT:  # pylint: disable=protected-access
        options.format = item_format
    return options


def _load_table(path, name, item_format, options, progress, preview, unpacked_limit=None):
    if item_format == "json":
        limit = reader.INFERENCE_ROWS if preview else (options.max_rows or None)
        return read_json(path, _stem_name(name), limit)
    options = _reader_options(options, item_format, name)
    if preview:
        # Un libro de Excel se lee celda a celda: con uno grande basta el principio.
        limit = BOOK_ROWS if _is_big_book(path, item_format) else reader.INFERENCE_ROWS
        return reader.load(path, options, name.rsplit("/", 1)[-1], limit=limit,
                           head_only=True, progress=progress, max_output=unpacked_limit)
    return reader.load(path, options, name.rsplit("/", 1)[-1], progress=progress,
                       max_output=unpacked_limit)


def _is_big_book(path, item_format):
    return item_format == "xlsx" and os.path.getsize(path) > PARTIAL_BYTES


def _is_utf16(data):
    return data[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\0" in data[:1000]


def _preview_from_head(head, complete, name, request, cache, item_format, progress):
    """Vista previa con solo el principio de un archivo. None si no basta."""
    if _is_utf16(head):
        return None
    data = _cut_partial(head, complete)
    if data.count(b"\n") < 2:
        return None
    path = _write_temporary(data, cache, name)
    try:
        return _load_table(path, name, item_format, request.options, progress, True)
    except ImportFailure:
        return None  # con el archivo entero se verá si el fallo es de verdad
    finally:
        _remove(path)


def load_file(request, server, cache, progress, preview):
    """Lee una tabla que está suelta en el repositorio."""
    item = request.file
    blob, name = item.blob, item.blob.name
    compressed = split_name(name)[2] != ""
    if preview and not cache.has(blob) and blob.size > PARTIAL_BYTES and not compressed \
            and item.format in TEXT_FORMATS:
        progress.say("Leyendo el principio del archivo…")
        try:
            remote = RemoteFile(server.file_url(blob.path), blob.size, progress)
            loaded = _preview_from_head(remote.read_range(0, PARTIAL_BYTES), False, name,
                                        request, cache, item.format, progress)
        except NoPartialRead:
            loaded = None
        if loaded is not None:
            return Content(loaded, Declaration(), blob=blob, partial=True)
    path, blob = cache.fetch(blob, server, stage(progress, 0, 60))
    progress = stage(progress, 60, 100)
    progress.say("Leyendo la tabla…")
    limit = reader.decompression_limit(blob.size, MAX_DOWNLOAD_MB) if compressed else None
    loaded = _load_table(path, name, item.format, request.options, progress, preview, limit)
    partial = preview and _is_big_book(path, item.format) and loaded.n_rows >= BOOK_ROWS
    return Content(loaded, Declaration(), blob=blob, partial=partial,
                   unpacked=0 if compressed else blob.size)


def load_zip(request, server, cache, progress, preview):
    """Lee una tabla o las imágenes de un ZIP."""
    blob = request.file.blob
    if preview:
        progress.say("Mirando dentro del ZIP…")
        try:
            return _load_zip(request, blob, server, cache, progress, True)
        except NoPartialRead:
            _, blob = cache.fetch(blob, server, progress)
    return _load_zip(request, blob, server, cache, progress, preview)


def _load_zip(request, blob, server, cache, progress, preview):
    archive = Archive.from_dict(cache.read_json(f"index/{blob.sha}.zip.json"))
    if archive is None:
        if not preview:
            _, blob = cache.fetch(blob, server, stage(progress, 0, 60))
        with _open_blob(blob, server, cache, progress) as stream, open_zip(stream) as opened:
            archive = read_archive(opened)
        _remember_zip(cache, blob, archive)
    members = [name for name, _ in archive.tables]
    if request.member in members:
        member = request.member
    elif archive.pictures:
        member = PICTURES
    elif members:
        member = members[0]
    else:
        raise ImportFailure("El ZIP no contiene ni imágenes ni tablas en un formato "
                            "que se pueda leer.")
    if member == PICTURES:
        result = load_images(request, archive.pictures, server, cache, progress, preview, blob,
                             keep=bool(members))
    else:
        if not preview:
            _, blob = cache.fetch(blob, server, stage(progress, 0, 60))
            progress = stage(progress, 60, 100)
        with _open_blob(blob, server, cache, progress) as stream, open_zip(stream) as opened:
            result = _load_member(request, opened, member, cache, progress, preview, blob)
    result.archive, result.member, result.blob = archive, member, result.blob or blob
    return result


def _remember_zip(cache, blob, archive):
    cache.write_json(f"index/{blob.sha}.zip.json", archive.to_dict())
    known = cache.read_json("zips.json")
    if known.get(blob.sha) != archive.summary():
        known[blob.sha] = archive.summary()
        cache.write_json("zips.json", known)


def _load_member(request, archive, member, cache, progress, preview, blob):
    info = archive.getinfo(member)
    name = _member_name(info)
    item_format = TABLE_FORMATS[split_name(name.rsplit("/", 1)[-1])[1]]
    progress.say(f"Descomprimiendo {name.rsplit('/', 1)[-1]}…")
    if preview and item_format in TEXT_FORMATS and not split_name(name)[2] \
            and info.file_size > PARTIAL_BYTES:
        head = _read_member(archive, member, PARTIAL_BYTES)
        loaded = _preview_from_head(head, False, name, request, cache, item_format, progress)
        if loaded is not None:
            return Content(loaded, Declaration(), partial=True, unpacked=info.file_size)
    limit = reader.decompression_limit(blob.size, MAX_DOWNLOAD_MB)
    path = _extract_table(archive, member, name, cache, progress, limit)
    try:
        progress.say("Leyendo la tabla…")
        loaded = _load_table(path, name, item_format, request.options, progress, preview, limit)
    finally:
        _remove(path)
    return Content(loaded, Declaration(), unpacked=info.file_size)


def _extract_table(archive, member, name, cache, progress, limit):
    extension = "".join(split_name(name.rsplit("/", 1)[-1])[1:])
    handle, path = tempfile.mkstemp(dir=cache.work_folder(), suffix=extension)
    total = 0
    try:
        with os.fdopen(handle, "wb") as target, archive.open(member) as source:
            for piece in iter(lambda: source.read(MB), b""):
                progress.check()
                total += len(piece)
                if total > limit:
                    raise reader._limit_exceeded(limit)  # pylint: disable=protected-access
                target.write(piece)
        return path
    except BaseException as error:
        _remove(path)
        if isinstance(error, RuntimeError):
            raise ImportFailure("El ZIP está protegido con contraseña.") from error
        if isinstance(error, (zipfile.BadZipFile, NotImplementedError, EOFError)):
            raise ImportFailure(f"El archivo ZIP está dañado: {error}") from error
        if isinstance(error, OSError):
            raise ImportFailure(f"No se puede descomprimir: {error}") from error
        raise


# ---------------------------------------------------------------- imágenes ----

def choose_pictures(pictures, per_class):
    """Como mucho `per_class` imágenes de cada categoría, repartidas por toda la lista."""
    if not per_class:
        return list(pictures)
    groups = OrderedDict()
    for index, picture in enumerate(pictures):
        groups.setdefault((picture.group, picture.category), []).append(index)
    chosen = []
    for indexes in groups.values():
        if len(indexes) > per_class:
            places = np.linspace(0, len(indexes) - 1, per_class).round().astype(int)
            indexes = [indexes[place] for place in places]
        chosen.extend(indexes)
    return [pictures[index] for index in sorted(chosen)]


def label_choices(dataset, pictures, catalog=None):
    """De dónde puede salir la etiqueta: [(clave, texto)]. La primera es la propuesta."""
    choices = []
    if any(picture.category for picture in pictures):
        choices.append((BY_FOLDER, "Las carpetas"))
    companions = []
    folder = catalog.folders.get(dataset.folder) if catalog is not None else None
    for other in folder.datasets if folder is not None else ():
        # Solo en la carpeta propia de un dataset; en una carpeta común no hay relación.
        if other.kind == TABLE and dataset.entry is not None and other.entry is dataset.entry:
            companions.append((other.files[0].blob.path, f"La tabla {other.files[0].blob.name}"))
    companions.sort(key=lambda item: not dataset.name.startswith(_stem_name(item[0])))
    choices += companions
    choices.append((NO_LABEL, "Sin etiquetas"))
    return choices


def _basename(value):
    text = urllib.parse.unquote(str(value)).replace("\\", "/").rstrip("/")
    return _plain(text.rsplit("/", 1)[-1])


def join_table(pictures, table):
    """Casa las imágenes con la tabla que las describe, por el nombre de archivo.

    Devuelve (posición de la fila de cada imagen o -1, columna usada) o None.
    """
    names = [_basename(picture.path) for picture in pictures]
    stems = [os.path.splitext(name)[0] for name in names]
    best = None
    for meta in table.columns:
        series = table.frame.iloc[:, meta.index]
        if pd.api.types.is_numeric_dtype(series.dtype):
            continue
        cells = [_basename(value) if value == value and value is not None else ""
                 for value in series]
        for mine in (names, stems):
            place = {}
            for row, cell in enumerate(cells):
                if cell:
                    place.setdefault(cell, row)
            rows = [place.get(name, -1) for name in mine]
            hits = sum(row >= 0 for row in rows)
            # A igual acierto, la columna que parece ser la de la imagen.
            score = (hits, bool(re.search(r"imag|foto|photo|file|fichero|path", _plain(meta.source))))
            if hits and (best is None or score > best[0]):
                best = (score, rows, meta.index)
    if best is None or best[0][0] < 0.5 * len(pictures):
        return None
    return best[1], best[2]


def _picture_columns(pictures, table, matched, declaration, entry):
    """Las columnas de un conjunto de imágenes: [(nombre, serie, tipo, rol, extra)]."""
    columns = []
    if table is not None:
        apply_declaration(table, declaration, entry)
    described = [] if table is None else [meta for meta in table.columns if meta.role != SKIP]
    if any(picture.category for picture in pictures) and \
            not any(meta.source.strip().lower() == CATEGORY for meta in described):
        role = META if any(meta.role == CLASS for meta in described) else CLASS
        columns.append((CATEGORY, [p.category or None for p in pictures], CATEGORICAL, role))
    if any(picture.group for picture in pictures):
        columns.append((GROUP, [p.group or None for p in pictures], CATEGORICAL, META))
    own = {IMAGE_NAME, IMAGE, SIZE, WIDTH, HEIGHT}
    if table is not None:
        rows, used = matched
        order = np.array(rows)
        for meta in described:
            if meta.index == used or meta.source.strip().lower() in own:
                continue
            series = table.frame.iloc[:, meta.index]
            taken = series.take(np.maximum(order, 0)).reset_index(drop=True)
            if (order < 0).any():
                taken = taken.astype(object).where(order >= 0, None).infer_objects()
            columns.append((meta.source.strip() or meta.name, taken, meta.type, meta.role,
                            meta.declared_values, meta.date_format))
    return columns


def _picture_loaded(name, pictures, extra, sizes=None, notes=()):
    """Un `Loaded` con una fila por imagen."""
    columns = list(extra)
    columns += [(IMAGE_NAME, [p.stem for p in pictures], TEXT, META),
                (IMAGE, [p.path for p in pictures], TEXT, META),
                (SIZE, [float(p.size) for p in pictures], NUMERIC, META)]
    if sizes is not None:
        columns += [(WIDTH, [w for w, _ in sizes], NUMERIC, META),
                    (HEIGHT, [h for _, h in sizes], NUMERIC, META)]
    frame = pd.DataFrame({f"c{i}": pd.Series(item[1]) for i, item in enumerate(columns)})
    names = [item[0] for item in columns]
    unique, _, _ = reader.unique_names(names)
    metas = []
    for index, item in enumerate(columns):
        series = frame.iloc[:, index]
        metas.append(ColumnMeta(
            index, item[0], unique[index], item[2], item[3], int(series.isna().sum()),
            int(series.nunique()), [str(value) for value in series.dropna().iloc[:3]],
            declared_values=item[4] if len(item) > 4 else None,
            date_format=item[5] if len(item) > 5 else None))
    return Loaded(frame, metas, "images", list(notes), name, complete=sizes is not None)


def load_images(request, pictures, server, cache, progress, preview, blob=None, keep=False):
    """Un conjunto de imágenes: las de un ZIP (`blob`) o sueltas en el repositorio."""
    dataset = request.dataset
    choices = label_choices(dataset, pictures, request.catalog)
    label = request.label if request.label in dict(choices) else choices[0][0]
    notes = []
    chosen = choose_pictures(pictures, request.per_class)
    declaration, table, matched = Declaration(), None, None
    if label not in (BY_FOLDER, NO_LABEL):
        companion = request.catalog.dataset_of(label)
        declaration = dataset_declaration(companion, server, cache, progress)
        path, _ = cache.fetch(companion.files[0].blob, server, progress)
        table = _load_table(path, companion.files[0].blob.name, companion.files[0].format,
                            Options(), progress, False)
        matched = join_table(chosen, table)
        if matched is None:
            notes.append(f"La tabla {companion.files[0].blob.name} no nombra estas imágenes: "
                         "no se puede usar para etiquetarlas.")
            table = None
        else:
            lost = sum(row < 0 for row in matched[0])
            if lost:
                notes.append(f"{format_int(lost)} imágenes no están en la tabla "
                             f"{companion.files[0].blob.name}: se quedan sin sus valores.")
    labelled = chosen
    if label == NO_LABEL:
        labelled = [Picture(p.source, p.path, p.size, "", p.group) for p in chosen]
    if preview:
        extra = _picture_columns(labelled, table, matched, declaration, dataset.entry)
        loaded = _picture_loaded(dataset.name, chosen, extra, None, notes)
        return Content(loaded, declaration, PICTURES, pictures=list(pictures), label=label,
                       labels=choices, partial=True)

    folder, blob = store_pictures(pictures, dataset, blob, server, cache, progress)
    if blob is not None and not keep:
        cache.forget(blob)  # las imágenes ya están fuera: el ZIP solo ocuparía sitio
    progress.say("Midiendo las imágenes…")
    sizes, broken = [], set()
    for index, picture in enumerate(chosen):
        if index % 200 == 0:
            progress.check()
            progress.update(70 + 30 * index / len(chosen))
        found = picture_size(os.path.join(folder, *picture.path.split("/")))
        if found is None:
            broken.add(index)
        else:
            sizes.append(found)
    if len(broken) == len(chosen):
        raise ImportFailure("No se puede leer ninguna de las imágenes.")
    if broken:
        notes.append(f"{format_int(len(broken))} imágenes están dañadas y se omiten "
                     f"(la primera, {chosen[min(broken)].path}).")
        keep = [index for index in range(len(chosen)) if index not in broken]
        chosen = [chosen[index] for index in keep]
        labelled = [labelled[index] for index in keep]
        if matched is not None:
            matched = ([matched[0][index] for index in keep], matched[1])
    extra = _picture_columns(labelled, table, matched, declaration, dataset.entry)
    loaded = _picture_loaded(dataset.name, chosen, extra, sizes, notes)
    return Content(loaded, declaration, PICTURES, pictures=list(pictures), label=label,
                   labels=choices, folder=folder, blob=blob)


def _images_sha(blobs):
    digest = hashlib.sha1()
    for blob in sorted(blobs, key=lambda item: item.path):
        digest.update(f"{blob.sha} {blob.path}\n".encode())
    return digest.hexdigest()


def picture_size(path):
    """(ancho, alto) de una imagen, o None si no se puede leer."""
    from PIL import Image  # lazy: lo trae matplotlib
    try:
        with Image.open(path) as image:
            return tuple(float(value) for value in image.size)
    except Exception:  # pylint: disable=broad-except
        return None  # Pillow lanza de todo con archivos dañados


def store_pictures(pictures, dataset, blob, server, cache, progress):
    """Deja todas las imágenes en la caché. Devuelve (carpeta, blob)."""
    folder = cache.images_path(blob.sha if blob is not None else _images_sha(dataset.images))
    if os.path.isdir(folder) and all(
            os.path.exists(os.path.join(folder, *picture.path.split("/")))
            for picture in pictures):
        return folder, blob
    if blob is None:
        def fetch(picture):
            return fetch_bytes(server.file_url(picture.source), progress, 100 * MB)[0]
        progress.say("Descargando las imágenes…")
        _write_pictures(folder, pictures, _in_parallel(fetch, pictures), cache, progress)
        return folder, None
    path, blob = cache.fetch(blob, server, stage(progress, 0, 60))
    progress.say("Extrayendo las imágenes…")
    with open(path, "rb") as stream, open_zip(stream) as archive:
        available = set(archive.namelist())
        if not all(picture.source in available for picture in pictures):
            raise ImportFailure("El ZIP ha cambiado en el repositorio. Pulsa «Actualizar» y "
                                "vuelve a cargarlo.")
        _write_pictures(folder, pictures,
                        ((item, _read_member(archive, item.source, item.size))
                         for item in pictures), cache, progress)
    return folder, blob


def _write_pictures(folder, pictures, contents, cache, progress):
    """Escribe las imágenes aparte y las pone en su sitio cuando están todas."""
    work = tempfile.mkdtemp(dir=cache.work_folder())
    try:
        made = set()
        for index, (picture, data) in enumerate(contents):
            if index % 20 == 0:
                progress.check()
                progress.update(60 + 10 * index / len(pictures))
            target = os.path.join(work, *picture.path.split("/"))
            if os.path.dirname(target) not in made:
                made.add(os.path.dirname(target))
                os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as stream:
                stream.write(data)
        os.makedirs(os.path.dirname(folder), exist_ok=True)
        shutil.rmtree(folder, ignore_errors=True)
        os.replace(work, folder)
    except OSError as error:
        raise ImportFailure(f"No se pueden guardar las imágenes: {error}") from error
    finally:
        shutil.rmtree(work, ignore_errors=True)


def sample_pictures(pictures, category=None, count=MAX_THUMBNAILS):
    """Una muestra de imágenes de todas las categorías, o de una."""
    if category is not None:
        pictures = [picture for picture in pictures if picture.category == category]
    groups = OrderedDict()
    for picture in pictures:
        groups.setdefault(picture.category, []).append(picture)
    chosen = []
    depth = 0
    while len(chosen) < min(count, len(pictures)):
        for items in groups.values():
            if depth < len(items) and len(chosen) < count:
                chosen.append(items[depth])
        depth += 1
    result, total = [], 0
    for picture in chosen:
        if result and total + picture.size > THUMBNAIL_BUDGET:
            continue
        total += picture.size
        result.append(picture)
    return result


def read_pictures(request, pictures, server, cache, progress):
    """Va dando (imagen, contenido) de unas pocas imágenes, sin bajar el conjunto."""
    blob = request.file.blob if request.file is not None else None
    sha = blob.sha if blob is not None else _images_sha(request.dataset.images)
    folder = cache.images_path(sha)
    pending = []
    for picture in pictures:
        path = os.path.join(folder, *picture.path.split("/"))
        if os.path.exists(path):
            with open(path, "rb") as stream:
                yield picture, stream.read()
        else:
            pending.append(picture)
    if not pending:
        return
    if blob is None:
        def fetch(picture):
            return fetch_bytes(server.file_url(picture.source), progress, 100 * MB)[0]
        yield from _in_parallel(fetch, pending)
        return
    if cache.has(blob) or blob.size <= SMALL_ZIP:
        with open(cache.fetch(blob, server, progress)[0], "rb") as stream:
            archive = open_zip(stream)
            for picture in pending:
                progress.check()
                yield picture, _read_member(archive, picture.source, picture.size)
        return
    url = server.file_url(blob.path)
    index = open_zip(io.BufferedReader(RemoteFile(url, blob.size, progress), BLOCK))

    def fetch_member(picture):
        return _fetch_member(url, blob.size, index.getinfo(picture.source), progress)
    yield from _in_parallel(fetch_member, pending)


_LOCAL_HEADER = struct.Struct("<4s5H3I2H")


def _fetch_member(url, size, info, progress):
    """Un miembro de un ZIP remoto, con una sola petición."""
    if info.flag_bits & 0x1:
        raise ImportFailure("El ZIP está protegido con contraseña.")
    start = info.header_offset
    # La cabecera local repite el nombre y añade unos datos extra de longitud desconocida.
    margin = _LOCAL_HEADER.size + 4 * len(info.filename) + len(info.extra) + 512
    end = min(size, start + margin + info.compress_size) - 1

    def run():
        with _open(url, {"Range": f"bytes={start}-{end}"}) as response:
            _check_range(response, size)
            return response.read()
    try:
        data = interruptible(run, progress)
        header = _LOCAL_HEADER.unpack_from(data)
        begin = _LOCAL_HEADER.size + header[9] + header[10]
        body = data[begin:begin + info.compress_size]
        if header[0] != b"PK\x03\x04" or len(body) != info.compress_size:
            raise ImportFailure("El archivo ZIP está dañado.")
        if info.compress_type == zipfile.ZIP_STORED:
            return body
        if info.compress_type == zipfile.ZIP_DEFLATED:
            return zlib.decompressobj(-15).decompress(body, info.file_size)
        raise ImportFailure("El ZIP usa un método de compresión que no se puede leer por partes.")
    except (struct.error, zlib.error) as error:
        raise ImportFailure(f"El archivo ZIP está dañado: {error}") from error
    except _NETWORK_ERRORS as error:
        raise _failure(error) from error


def _in_parallel(function, items):
    with concurrent.futures.ThreadPoolExecutor(PARALLEL) as pool:
        jobs = {pool.submit(function, item): item for item in items}
        try:
            for job in concurrent.futures.as_completed(jobs):
                yield jobs[job], job.result()
        finally:
            for job in jobs:
                job.cancel()


# ------------------------------------------------------------- todo junto ----

def read_dataset(request, server, cache, progress=None, preview=False):
    """Lee lo que pide `request`; `preview` lee solo lo necesario para enseñarlo."""
    progress = progress or Progress()
    dataset = request.dataset
    try:
        if dataset.images:
            pictures = label_pictures([(blob.path, blob.path, blob.size)
                                       for blob in dataset.images])
            return load_images(request, pictures, server, cache, progress, preview)
        if request.file.zipped:
            content = load_zip(request, server, cache, progress, preview)
        else:
            content = load_file(request, server, cache, progress, preview)
    except NoPartialRead as error:
        raise ImportFailure("El servidor no permite leer el archivo por partes.") from error
    if content.member != PICTURES:
        if len(content.loaded.columns) > WIDE_COLUMNS:
            _keep_counts_numeric(content.loaded)
        else:
            content.declaration = dataset_declaration(dataset, server, cache, progress)
            if content.declaration.failed:
                content.loaded.notes.append(
                    "No se ha podido leer la ficha del dataset: los tipos y los roles de las "
                    "columnas son los deducidos de los datos.")
        _keep_links_as_text(content.loaded)
        apply_declaration(content.loaded, content.declaration, dataset.entry)
        if content.loaded.name:
            content.loaded.name = _stem_name(content.member or request.file.blob.name)
    return content


def _keep_links_as_text(loaded):
    """Los enlaces a imágenes son texto aunque se repitan: así los lee Image Analytics."""
    for meta in loaded.columns:
        if meta.type == CATEGORICAL and _image_links(loaded.frame.iloc[:, meta.index]):
            meta.type, meta.role = TEXT, META


def _keep_counts_numeric(loaded):
    dtypes = list(loaded.frame.dtypes)  # una vez: con miles de columnas es caro
    for meta in loaded.columns:
        dtype = dtypes[meta.index]
        if meta.type == CATEGORICAL and meta.declared_values is None and \
                dtype.kind in "iuf":
            meta.type = NUMERIC


def to_table(content, choices, progress=None):
    """La tabla de Orange, con las imágenes marcadas para Image Analytics."""
    table, notes = reader.frame_to_table(content.loaded, choices, progress)
    used = [(meta, choice) for meta, choice in zip(content.loaded.columns, choices)
            if choice.role != SKIP]
    names, _, _ = reader.unique_names([choice.name for _, choice in used])
    for (meta, choice), name in zip(used, names):
        if choice.type != TEXT:
            continue
        if content.folder and meta.source == IMAGE:
            table.domain[name].attributes.update(
                {"type": "image", "origin": content.folder})
        elif not content.folder and _image_links(content.loaded.frame.iloc[:, meta.index]):
            table.domain[name].attributes["type"] = "image"
    return table, notes


def _image_links(series):
    """Si una columna son direcciones web de imágenes."""
    values = [str(value) for value in series.dropna().iloc[:50]]
    return bool(values) and all(
        value.lower().startswith(("http://", "https://")) and
        os.path.splitext(urllib.parse.urlsplit(value).path)[1].lower() in IMAGE_EXTENSIONS
        for value in values)


def read_documents(catalog, dataset, server, progress):
    """Los textos que acompañan a un dataset: [(blob, texto o None)]."""
    folder = catalog.folders.get(dataset.folder)
    result = []
    for blob in folder.documents if folder is not None else ():
        text = None
        if blob.name.lower().endswith((".md", ".txt")) and blob.size <= MAX_DOCUMENT:
            try:
                data, _ = fetch_bytes(server.file_url(blob.path), progress, MAX_DOCUMENT)
                text = data.decode("utf-8", "replace")
            except ImportFailure:
                pass
        result.append((blob, text))
    return result
