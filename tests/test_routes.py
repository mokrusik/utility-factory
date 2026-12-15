"""Exercise generated pages via set_content; external navigation blocked in this environment."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from PIL import Image
from io import BytesIO
import mimetypes, os, tempfile, zipfile, base64, re
root=Path(__file__).resolve().parents[1]/'site'
routes={'/':'image/webp','/webp-to-jpg/':'image/jpeg','/png-to-jpg/':'image/jpeg','/jpg-to-webp/':'image/webp','/compress-image/':'image/webp','/resize-image/':'image/jpeg'}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':920},accept_downloads=True);errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 def serve(route):
  path=urlparse(route.request.url).path
  f=root/path.lstrip('/')
  if f.is_dir():f=f/'index.html'
  if not f.is_file() or not f.resolve().is_relative_to(root):return route.fulfill(status=404,body='not found')
  headers={'Content-Type':mimetypes.guess_type(f.name)[0] or 'application/octet-stream'}
  if f.suffix=='.zip':headers['Content-Disposition']='attachment; filename="'+f.name+'"'
  route.fulfill(status=200,headers=headers,body=f.read_bytes())
 page.route('https://utility.test/**',serve)
 img=BytesIO();Image.new('RGBA',(400,200),(35,140,130,100)).save(img,format='PNG');payload={'name':'test.png','mimeType':'image/png','buffer':img.getvalue()}
 titles=set()
 for path,mime in routes.items():
  page.close();page=browser.new_page(viewport={'width':1280,'height':920},accept_downloads=True);page.on('pageerror',lambda e: errors.append(str(e)));page.set_default_timeout(6000)
  page.set_content((root/path.lstrip('/')/'index.html').read_text(encoding='utf-8'))
  assert page.title() not in titles;titles.add(page.title());assert page.locator('#format').input_value()==mime
  page.locator('#files').set_input_files(payload);page.locator('#width').fill('120');page.locator('#convert').click();page.get_by_text('Готово: 1 из 1.').wait_for()
  with page.expect_download() as dl:page.get_by_role('link',name='Скачать',exact=True).click()
  with Image.open(dl.value.path()) as result:assert result.size==(120,60);assert result.format=={'image/jpeg':'JPEG','image/webp':'WEBP'}[mime]
  print('PASS',path,'title, default, conversion and download')
  page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.set_viewport_size({'width':1280,'height':920})
 page.close();page=browser.new_page(viewport={'width':1280,'height':920},accept_downloads=True)
 pdf_html=(root/'pdf-toolkit/index.html').read_text(encoding='utf-8')
 page.set_content(pdf_html.replace('src="preview.png"','src="data:image/png;base64,'+base64.b64encode((root/'pdf-toolkit/preview.png').read_bytes()).decode()+'"'))
 page.locator('img').evaluate('(img)=>img.decode()');assert page.locator('img').evaluate('(img)=>img.naturalWidth>0')
 archive=root/page.get_by_role('link',name='Скачать исходники и инструкцию').get_attribute('href').lstrip('/')
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;assert any(n.endswith('app.py') for n in z.namelist())
 print('PASS PDF page, screenshot, archive target and integrity (no HTTP download)')
 assert not errors,errors;print('PASS no JavaScript errors')
 
 if os.environ.get('PREVIEW_DIR'):page.screenshot(path=str(Path(os.environ['PREVIEW_DIR'])/'Utility-Factory-v0.3-pdf-page.png'),full_page=True)
 page.close();page=browser.new_page(viewport={'width':1280,'height':920});page.set_content((root/'webp-to-jpg/index.html').read_text(encoding='utf-8'))
 if os.environ.get('PREVIEW_DIR'):page.screenshot(path=str(Path(os.environ['PREVIEW_DIR'])/'Utility-Factory-v0.3-webp-page.png'),full_page=True)
 browser.close()
