"""Local PDF operations. No network, telemetry or partner integrations."""
from pathlib import Path
from contextlib import ExitStack
import os, re, tempfile
from pypdf import PdfReader, PdfWriter
from PIL import Image, ImageOps


def pages_from_text(value, count):
    value = value.strip()
    if not value:
        return list(range(count))
    result = []
    for token in value.split(','):
        m = re.fullmatch(r'\s*(\d+)\s*(?:-\s*(\d+)\s*)?', token)
        if not m:
            raise ValueError('Укажите страницы через запятую, например: 1-3, 5, 8.')
        start, end = int(m[1]), int(m[2] or m[1])
        if not 1 <= start <= end <= count:
            raise ValueError(f'Диапазон {token.strip()} вне границ 1–{count}.')
        result.extend(range(start-1, end))
    return result


def _reader(stack, path):
    r = PdfReader(stack.enter_context(open(path, 'rb')))
    if r.is_encrypted:
        raise ValueError(f'PDF защищён паролем: {Path(path).name}. Сначала снимите защиту.')
    if not len(r.pages):
        raise ValueError(f'В документе нет страниц: {Path(path).name}.')
    return r


def _atomic(out, inputs, action):
    out = Path(out)
    if any(out.resolve() == Path(p).resolve() for p in inputs):
        raise ValueError('Нельзя перезаписывать исходный файл.')
    if out.exists() and any(os.path.samefile(out, p) for p in inputs):
        raise ValueError('Нельзя перезаписывать исходный файл.')
    fd, temp = tempfile.mkstemp(prefix='.pdfkit-', suffix='.pdf', dir=out.parent)
    os.close(fd)
    try:
        result = action(Path(temp))
        os.replace(temp, out)
        return result
    finally:
        Path(temp).unlink(missing_ok=True)


def _write(writer, target):
    with open(target, 'wb') as f:
        writer.write(f)


def merge(paths, out):
    if len(paths) < 2:
        raise ValueError('Добавьте минимум два PDF.')
    def run(target):
        with ExitStack() as stack:
            writer = PdfWriter()
            for path in paths:
                writer.append(_reader(stack, path), import_outline=False)
            count = len(writer.pages)
            _write(writer, target)
            return f'Объединено страниц: {count}.'
    return _atomic(out, paths, run)


def extract(path, out, selection):
    if not selection.strip():
        raise ValueError('Укажите страницы, которые нужно извлечь.')
    def run(target):
        with ExitStack() as stack:
            reader = _reader(stack, path)
            indices = pages_from_text(selection, len(reader.pages))
            writer = PdfWriter()
            writer.append(reader, pages=indices, import_outline=False)
            _write(writer, target)
            return f'Извлечено страниц: {len(indices)}.'
    return _atomic(out, [path], run)


def rotate(path, out, angle, selection=''):
    if angle not in (90, 180, 270):
        raise ValueError('Выберите угол поворота.')
    def run(target):
        with ExitStack() as stack:
            reader = _reader(stack, path)
            indices = set(pages_from_text(selection, len(reader.pages)))
            writer = PdfWriter(clone_from=reader)
            for i in indices:
                writer.pages[i].rotate(angle)
            _write(writer, target)
            return f'Повёрнуто страниц: {len(indices)}.'
    return _atomic(out, [path], run)


def images_to_pdf(paths, out, layout='a4', quality=90):
    if not paths:
        raise ValueError('Добавьте изображения.')
    if layout not in ('a4', 'original') or not 1 <= quality <= 100:
        raise ValueError('Некорректные параметры изображений.')
    def run(target):
        pages = []
        try:
            for path in paths:
                with Image.open(path) as raw:
                    fixed = ImageOps.exif_transpose(raw)
                    rgba = fixed.convert('RGBA')
                    rgb = Image.new('RGB', rgba.size, 'white')
                    rgb.paste(rgba, mask=rgba.getchannel('A'))
                    rgba.close()
                    if fixed is not raw:
                        fixed.close()
                    if layout == 'a4':
                        canvas = Image.new('RGB', (1754, 2480) if rgb.height >= rgb.width else (2480, 1754), 'white')
                        rgb.thumbnail((canvas.width-160, canvas.height-160), Image.Resampling.LANCZOS)
                        canvas.paste(rgb, ((canvas.width-rgb.width)//2,(canvas.height-rgb.height)//2))
                        rgb.close()
                        rgb = canvas
                    else:
                        rgb.thumbnail((5000,5000), Image.Resampling.LANCZOS)
                    pages.append(rgb)
            pages[0].save(target, 'PDF', save_all=True, append_images=pages[1:], resolution=212 if layout=='a4' else 150, quality=quality)
            return f'Создан PDF: {len(pages)} стр.'
        finally:
            for page in pages:
                page.close()
    return _atomic(out, paths, run)


def compress(path, out):
    import shutil
    def run(target):
        old = Path(path).stat().st_size
        with ExitStack() as stack:
            reader = _reader(stack, path)
            writer = PdfWriter(clone_from=reader)
            for page in writer.pages:
                page.compress_content_streams(level=9)
            writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)
            _write(writer, target)
        new = target.stat().st_size
        if new >= old:
            shutil.copyfile(path, target)
            return 'Без потери качества уменьшить размер не удалось. Сохранена исходная копия.'
        return f'Размер уменьшен на {(old-new)/old:.1%}: {old/1024:.0f} → {new/1024:.0f} КБ.'
    return _atomic(out, [path], run)
