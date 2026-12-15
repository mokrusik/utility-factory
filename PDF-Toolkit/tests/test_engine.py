import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from pypdf import PdfWriter, PdfReader
from PIL import Image
import engine

@pytest.fixture
def docs(tmp_path):
    paths=[]
    for i, widths in enumerate(([100,200,300],[400,500])):
        p=tmp_path/f'{i}.pdf';w=PdfWriter()
        for width in widths:w.add_blank_page(width=width,height=600)
        w.write(p);paths.append(p)
    return paths

def widths(p):return [int(page.mediabox.width) for page in PdfReader(p).pages]

def test_merge(docs,tmp_path):
    out=tmp_path/'out.pdf';engine.merge(docs,out);assert widths(out)==[100,200,300,400,500]

def test_extract(docs,tmp_path):
    out=tmp_path/'out.pdf';engine.extract(docs[0],out,'3,1-2,1');assert widths(out)==[300,100,200,100]

def test_rotate(docs,tmp_path):
    out=tmp_path/'out.pdf';engine.rotate(docs[0],out,90,'2');assert [p.rotation for p in PdfReader(out).pages]==[0,90,0]

@pytest.mark.parametrize('bad',['0','1-4','3-1','a','1,,2'])
def test_bad_range(bad):
    with pytest.raises(ValueError):engine.pages_from_text(bad,3)

def test_compress(docs,tmp_path):
    out=tmp_path/'out.pdf';engine.compress(docs[0],out);assert widths(out)==widths(docs[0]);assert out.stat().st_size<=docs[0].stat().st_size

def test_images(tmp_path):
    paths=[tmp_path/'a.png',tmp_path/'b.jpg'];Image.new('RGBA',(100,200),(255,0,0,0)).save(paths[0]);Image.new('RGB',(200,100),'blue').save(paths[1]);out=tmp_path/'out.pdf';engine.images_to_pdf(paths,out);r=PdfReader(out);assert len(r.pages)==2;assert r.pages[0].mediabox.width<r.pages[0].mediabox.height;assert r.pages[1].mediabox.width>r.pages[1].mediabox.height

def test_no_overwrite(docs):
    before=docs[0].read_bytes()
    with pytest.raises(ValueError):engine.merge(docs,docs[0])
    assert docs[0].read_bytes()==before

def test_failed_operation_keeps_existing(docs,tmp_path):
    out=tmp_path/'out.pdf';out.write_bytes(b'old')
    with pytest.raises(ValueError):engine.extract(docs[0],out,'99')
    assert out.read_bytes()==b'old';assert not list(tmp_path.glob('.pdfkit-*'))

def test_encryption(tmp_path):
    p=tmp_path/'protected.pdf';w=PdfWriter();w.add_blank_page(100,100);w.encrypt('secret');w.write(p)
    with pytest.raises(ValueError):engine.rotate(p,tmp_path/'out.pdf',90)
