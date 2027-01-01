import pytest, os, re, zipfile, anemone
from PIL import Image
from requests_cache import CachedSession

@pytest.fixture()
def wav():
    r = os.system("sox -n test.wav synth 3 sine 300-3300")
    assert not r, "Unable to generate test sound"
    yield "test.wav" ; os.remove("test.wav")
expected_sha256_mp3 = '69c1e36a838648e6cca4ef92c6e904691190458745a1febcab312dee262456dc.mp3'

@pytest.fixture()
def jpg():
    Image.new("RGB",(1,1)).save("test.jpg")
    yield "test.jpg" ; os.remove("test.jpg")

def test_audioOnly_daisy2(wav):
    anemone.anemone(wav,'test_daisy.zip',warnings_are_errors=True)
    ncc = zipfile.ZipFile("test_daisy.zip","r").open('ncc.html').read()
    os.remove("test_daisy.zip")
    assert b'>test<' in ncc
def test_audioOnly_daisy3(wav):
    anemone.anemone(wav,'test_daisy.zip',warnings_are_errors=True,daisy3=True)
    ncx = zipfile.ZipFile("test_daisy.zip","r").open('navigation.ncx').read()
    os.remove("test_daisy.zip")
    assert b'>test<' in ncx
def test_cache_recoded(wav):
    anemone.anemone(wav,'test_daisy.zip',warnings_are_errors=True,daisy3=True,cache_recoded=True)
    os.remove("test_daisy.zip")
    assert os.listdir('cache/recoded')==[expected_sha256_mp3]
    os.system('rm -r cache')
def test_requestscache_recoded(wav):
    session = CachedSession('test_cache')
    anemone.anemone(wav,'test_daisy.zip',warnings_are_errors=True,daisy3=True,cache=session,cache_recoded=True)
    anemone.anemone(wav,'test_daisy.zip',warnings_are_errors=True,daisy3=True,cache=session,cache_recoded=True) # check rerun (retrieval) OK
    os.remove("test_daisy.zip")
    assert session.cache.get_response(expected_sha256_mp3)
    os.remove("test_cache.sqlite")
def test_full_daisy3(wav):
    anemone.anemone(wav,'<h1 data-pid="T">heading</h1><p data-pid="U">para</p>','{"markers":[{"id":"T","time":"1"},{"id":"U","time":"2"}]}','test_daisy.zip',warnings_are_errors=True,daisy3=True)
    z = zipfile.ZipFile("test_daisy.zip","r")
    ncx = z.open('navigation.ncx').read()
    smil = z.open('0001.smil').read()
    del z ; os.remove("test_daisy.zip")
    assert b'<navLabel><text>heading</text><audio src="0001.mp3" clipBegin="0:00:00.000" clipEnd="0:00:02.000"/></navLabel>' in ncx
    assert re.search(b'<audio src="0001.mp3" clipBegin="0:00:02.000" clipEnd="0:00:03.0[0-9][0-9]" id="aud1.1" />',smil) # small length change on recode is OK
def test_json_transcript(wav):
    anemone.anemone(wav,{"version":"1.0.0","segments":[{"speaker":"voice 1","startTime":0,"endTime":1.5,"body":"Testing 123"},{"speaker":"voice 2","startTime":1.5,"endTime":3,"body":"another voice"}]},'test_daisy.zip',warnings_are_errors=True,daisy3=True,chapter_titles="Script 1")
    z = zipfile.ZipFile("test_daisy.zip","r")
    xml = z.open('0001.xml').read()
    smil = z.open('0001.smil').read()
    del z ; os.remove("test_daisy.zip")
    assert re.search(b'<audio src="0001.mp3" clipBegin="0:00:01.500" clipEnd="0:00:03.0[0-9][0-9]" id="aud1.2" />',smil) # 1.0 = h1
    assert b'<level1><h1 id="p1">Script 1</h1>' in xml
def test_images(wav,jpg):
    anemone.anemone(wav,'<h1 data-pid="T">heading</h1><img data-zoom="test.jpg"><p data-pid="U">para</p>','{"markers":[{"id":"T","time":"1"},{"id":"U","time":"2"}]}','test_daisy.zip',warnings_are_errors=True,daisy3=True)
    xml = zipfile.ZipFile("test_daisy.zip","r").open('0001.xml').read()
    os.remove("test_daisy.zip")
    assert b'</h1><p><imggroup><img src="1.jpg" id="i0" /></imggroup></p>' in xml
def test_verse_numbering(wav):
    anemone.anemone(wav,'<p data-pid="A">47 one</p><p data-pid="B">2 two</p><p data-pid="C">3 three</p>','{"markers":[{"id":"A","time":"0"},{"id":"B","time":"1"},{"id":"C","time":"2"}]}','test_daisy.zip',warnings_are_errors=True,ignore_chapter_skips=True,daisy3=True)
    z = zipfile.ZipFile("test_daisy.zip","r")
    xml = z.open('0001.xml').read()
    ncx = z.open('navigation.ncx').read()
    del z ; os.remove("test_daisy.zip")
    assert b'<level1><h1 id="p1">47</h1>' in xml
    assert b'<p id="p2">47:1 ' in xml
    print(ncx)
    assert b'<navLabel><text>47</text><audio src="0001.mp3" clipBegin="0:00:00.000" clipEnd="0:00:00.001"/></navLabel>' in ncx
def test_errors(wav):
    with pytest.raises(anemone.AnemoneError) as e: anemone.anemone(wav,'<p data-pid="A">47 one</p><p data-pid="B">2 two</p><p data-pid="C">3 three</p>','{"markers":[{"id":"A","time":"0"},{"id":"B","time":"1"},{"id":"C","time":"2"}]}','test_daisy.zip',chapter_titles="Chapter 74",warnings_are_errors=True,ignore_chapter_skips=True,daisy3=True)
    assert "Title for chapter 47 is 'Chapter 74' which does not contain the expected '47' (extracted from '47 one')" in str(e.value)
    assert not os.path.exists('test_daisy.zip')
@pytest.mark.parametrize("daisy3", [False, True])
@pytest.mark.parametrize("title", ["Liszt & Chopin", "Liszt &amp; Chopin"])
def test_publication_metadata(tmp_path, daisy3, title):
    from xml.etree import ElementTree as ET
    output = str(tmp_path / "book_daisy.zip")
    creator = 'Pat "P" <Jones>'
    url = "https://example.org/book?a=1&b=2"
    anemone.anemone('<p data-pid="A">Tea &amp; biscuits</p>',
        output, daisy3=daisy3, title=title, creator=creator,
        publisher="A & B", reader="J & K", url=url, warnings_are_errors=True)
    with zipfile.ZipFile(output) as book:
        docs = {f:ET.fromstring(book.read(f)) for f in book.namelist()
                if f.endswith((".htm",".html",".smil",".xml",".opf",".ncx"))}
    nav = docs["navigation.ncx" if daisy3 else "ncc.html"]
    meta = {m.get("name"):m.get("content") for m in nav.findall(".//{*}meta")}
    assert meta["dc:title"] == "Liszt & Chopin"
    assert meta["dc:creator"] == creator
    assert meta["dc:identifier"] == url
    assert meta["dc:publisher"] == "A & B"
    assert meta["ncc:narrator"] == "J & K"
    chapter = docs["0001.xml" if daisy3 else "0001.htm"]
    assert "Tea & biscuits" in "".join(chapter.itertext())

def test_warning_callback():
    warnings = []
    def wc(s): warnings.append(s)
    anemone.anemone("<p data-pid=A>one</p><p data-pid=B>two</p>","test_daisy.zip",warning_callback=wc,chapter_titles="Chapter 74")
    htm = zipfile.ZipFile("test_daisy.zip","r").open('0001.htm').read()
    os.remove("test_daisy.zip")
    assert warnings==["Title for chapter 1 is 'Chapter 74' which does not contain the expected '1' (from automatic numbering as nothing was extracted from 'one')"]
    assert b'<h1 id="p1">Chapter 74</h1>' in htm
def test_progress_callback(): # and text only
    progress = []
    def pc(s): progress.append(s)
    anemone.anemone("<p data-pid=A>one</p><p data-pid=B>two</p>","test_daisy.zip",progress_callback=pc)
    os.remove("test_daisy.zip")
    assert progress==[7,15,85,100]
def test_info_callback():
    info = []
    def ic(s): info.append(s)
    anemone.anemone("<p data-pid=A>one</p><p data-pid=B>two</p>","test_daisy.zip",info_callback=ic)
    os.remove("test_daisy.zip")
    assert info==["Wrote test_daisy.zip"]
# ruff:noqa:E401,E701,E702
