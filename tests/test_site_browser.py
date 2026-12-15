from playwright.sync_api import sync_playwright
from PIL import Image
from pathlib import Path
import tempfile
root=Path(__file__).resolve().parents[1]/'site'
with tempfile.TemporaryDirectory() as td:
 p=Path(td); im=Image.new('RGBA',(400,200),(35,140,130,100)); im.save(p/'test.png'); (p/'bad.png').write_bytes(b'bad image')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH'),args=['--no-sandbox']); page=browser.new_page(viewport={'width':1280,'height':920},accept_downloads=True); errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.set_content((root/'index.html').read_text());page.screenshot(path=str(p/'desktop-preview.png'),full_page=True)
  for mime,ext in [('image/jpeg','jpg'),('image/png','png'),('image/webp','webp')]:
   page.locator('#files').set_input_files(str(p/'test.png'));page.locator('#format').select_option(mime);page.locator('#width').fill('100');page.locator('#convert').click();page.get_by_text('Готово: 1 из 1.').wait_for();
   with page.expect_download() as dl:page.get_by_role('link',name='Скачать',exact=True).click()
   out=p/f'out.{ext}';dl.value.save_as(out)
   with Image.open(out) as result:assert result.size==(100,50),result.size; assert result.format=={'jpg':'JPEG','png':'PNG','webp':'WEBP'}[ext]; assert result.mode=='RGB' if ext=='jpg' else True
   page.locator('#clear').click();print('PASS',ext,'resize/download')
  page.locator('#files').set_input_files([str(p/'test.png'),str(p/'bad.png')]);page.locator('#convert').click();page.get_by_text('Готово: 1 из 2.').wait_for(); assert page.get_by_role('link',name='Скачать',exact=True).count()==1;print('PASS invalid image does not stop batch')
  page.locator('#clear').click(); assert page.locator('#convert').is_disabled();print('PASS clear')
  assert (root/page.get_by_role('link',name='Скачать исходники').get_attribute('href').lstrip('/')).is_file();print('PASS PDF target exists (not browser download)')
  page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(p/'mobile-preview.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');print('PASS mobile width');assert not errors,errors;print('PASS no JavaScript errors');browser.close()
