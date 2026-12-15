"""Generate focused conversion routes, local download page, and optional sitemap."""
from pathlib import Path
from html import escape
from urllib.parse import urlparse
import argparse, re, shutil
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
ROUTES={
 'webp-to-jpg':('WebP в JPG онлайн','Преобразуйте WebP в JPG для программ, сайтов и документов, которым нужен JPEG. Прозрачный фон заменяется белым.','image/jpeg','100','Выберите WebP, оставьте качество 100% или уменьшите его для компактного JPEG.'),
 'png-to-jpg':('PNG в JPG онлайн','Переведите PNG в JPEG, чтобы уменьшить вес фотографий. Прозрачность будет заменена белым фоном.','image/jpeg','90','Для скриншотов с мелким текстом PNG может оказаться качественнее JPG.'),
 'jpg-to-webp':('JPG в WebP онлайн','Переведите JPEG в современный формат WebP для публикации на сайте или в блоге.','image/webp','85','Сравните размеры исходника и результата: повторное сжатие не всегда экономит место.'),
 'compress-image':('Сжать фото онлайн','Уменьшите вес фотографий, выбрав качество и максимальные размеры. Обрабатывайте до 20 файлов за один раз.','image/webp','75','Для отправки фото часто достаточно ограничить ширину до 1600 пикселей. Итоговый размер зависит от изображения.'),
 'resize-image':('Изменить размер фото онлайн','Укажите максимальную ширину и высоту фотографии в пикселях. Пропорции сохраняются, исходник не меняется.','image/jpeg','90','Например, для картинки шириной не более 1080 пикселей введите 1080 в поле ширины.'),
}
NAV='<nav aria-label="Другие инструменты" style="display:flex;flex-wrap:wrap;gap:8px 18px;margin:20px 0 0">'+ ' · '.join(f'<a href="/{slug}/">{escape(x[0])}</a>' for slug,x in ROUTES.items())+' · <a href="/pdf-toolkit/">PDF Toolkit</a></nav>'
def main():
 p=argparse.ArgumentParser();p.add_argument('--base-url', default='https://utility-factory.netlify.app');a=p.parse_args(); base=(a.base_url or '').rstrip('/')
 if base:
  u=urlparse(base)
  if u.scheme!='https' or not u.hostname or u.path or u.query or u.fragment or u.username: raise SystemExit('Use an HTTPS site origin, without path.')
 # Preserve original prototype as template, generated output can be rebuilt repeatedly.
 template=(ROOT/'scripts'/'converter-template.html').read_text(encoding='utf-8')
 template=template.replace('href="pdf-toolkit-source.zip"','href="/pdf-toolkit-source.zip"').replace('Скачать исходники</a>','Скачать исходники</a> <a href="/pdf-toolkit/">Подробнее о программе</a>')
 template=template.replace('</main>',NAV+'</main>').replace('версия 0.2','версия 0.3')
 template=template.replace('<header><b>','<header><b>').replace('<span class="mark">U/F</span> Utility Factory','<a style="color:inherit;text-decoration:none" href="/"><span class="mark">U/F</span> Utility Factory</a>')
 def canonical(s,path):
  return s.replace('</head>',(f'<link rel="canonical" href="{escape(base+path,quote=True)}">' if base else '')+'</head>',1)
 (SITE/'index.html').write_text(canonical(template,'/'),encoding='utf-8')
 for slug,(title,desc,fmt,quality,tip) in ROUTES.items():
  s=re.sub(r'<title>.*?</title>',f'<title>{escape(title)} бесплатно — Utility Factory</title>',template,count=1)
  s=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{escape(desc,quote=True)}">',s,count=1)
  s=s.replace('<h1>Конвертер изображений</h1>',f'<h1>{escape(title)}</h1>')
  s=s.replace('Переводите фото в JPG, PNG или WebP, уменьшайте размеры и меняйте качество. Ваши файлы не отправляются на сервер.',escape(desc)+' Файлы не отправляются на сервер.')
  s=s.replace(f'<option value="{fmt}">',f'<option value="{fmt}" selected>')
  s=s.replace('id="qvalue">85','id="qvalue">'+quality).replace('max="100" value="85"','max="100" value="'+quality+'"')
  s=s.replace('<div class="layout">',f'<p class="note">{escape(tip)}</p><div class="layout">',1)
  dest=SITE/slug;dest.mkdir(exist_ok=True);(dest/'index.html').write_text(canonical(s,'/'+slug+'/'),encoding='utf-8')
 pdf=SITE/'pdf-toolkit';pdf.mkdir(exist_ok=True);shutil.copyfile(ROOT/'PDF-Toolkit'/'preview.png',pdf/'preview.png')
 css=re.search(r'<style>.*?</style>',template,re.S).group(0)
 s='''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="PDF Toolkit: объединение PDF, поворот и извлечение страниц, фото в PDF и оптимизация. Бесплатно, локально, русский интерфейс."><title>PDF Toolkit — бесплатная программа для PDF</title>'''+css+'''</head><body><header><b><a href="/" style="color:inherit;text-decoration:none"><span class="mark">U/F</span> Utility Factory</a></b><small>Бесплатные инструменты</small></header><main><div class="eyebrow">ИНСТРУМЕНТ 01 / ДОКУМЕНТЫ</div><h1>PDF Toolkit</h1><p>Бесплатная программа для работы с PDF на компьютере. Ваши документы не отправляются на сервер.</p><div class="layout"><section class="panel"><h2>Пять инструментов</h2><ul><li>Объединение документов</li><li>Извлечение страниц</li><li>Поворот страниц</li><li>Фото в PDF</li><li>Оптимизация структуры PDF</li></ul><p>Предварительная версия: архив исходного кода, для запуска нужен Python. Windows-сборка успешно прошла автоматическую проверку запуска; постоянный релиз пока готовится.</p><a class="btn" href="/pdf-toolkit-source.zip" download>Скачать исходники и инструкцию</a><p class="note" style="margin-top:12px">Нет рекламы, дополнительных установщиков или регистрации. Защищённые паролем PDF не поддерживаются.</p></section><section class="panel"><img src="preview.png" alt="Скриншот интерфейса PDF Toolkit" style="display:block;width:100%;border-radius:8px"></section></div><section class="faq"><h2>Как запустить на Windows</h2><p>Распакуйте архив, установите Python при необходимости, затем запустите launch-windows.bat. Первый запуск устанавливает библиотеки.</p><h2>Что означает сжатие PDF?</h2><p>Программа оптимизирует структуру документа без повторного сжатия изображений. Уменьшение размера не гарантируется. Редактирование PDF может нарушить цифровую подпись.</p></section>'''+NAV+'''</main><footer>Utility Factory · предварительная версия</footer></body></html>'''
 (pdf/'index.html').write_text(canonical(s,'/pdf-toolkit/'),encoding='utf-8')
 (SITE/'robots.txt').write_text('User-agent: *\nDisallow:\n'+(f'Sitemap: {base}/sitemap.xml\n' if base else ''),encoding='utf-8')
 paths=['/']+['/'+x+'/' for x in ROUTES]+['/pdf-toolkit/']
 if base:
  (SITE/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{escape(base+x)}</loc></url>\n' for x in paths)+'</urlset>\n',encoding='utf-8')
 else:(SITE/'sitemap.xml').unlink(missing_ok=True)
 print(f'Generated {len(paths)} pages. Sitemap: {bool(base)}')
if __name__=='__main__':main()
