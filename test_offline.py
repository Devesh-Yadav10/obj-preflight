"""Local, dependency-free release checks. Never fetch linked URLs."""
from html.parser import HTMLParser
import json
import re
from pathlib import Path
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / 'docs'
NAMES = ('index.html guide.html repair.html glb-optimizer.html obj-polygon-reducer.html '
         'gltf-to-glb.html roblox-mesh-optimizer.html blender-mesh-checker.html mesh-repair.html '
         'app.js optimize.js viewer.js demo.js geometry.js gltf.js io.js jobs.js model.js theme.css '
         'tools.css manifest.webmanifest meshpilot.svg sw.js').split()


def archive(source, dest, version='0.6.0'):
    folder = 'MeshPilot-v' + version
    files = {'docs/' + n: (source / 'docs' / n).read_bytes().rstrip(b'\n') + b'\n' for n in NAMES}
    files['LICENSE'] = (source / 'LICENSE').read_bytes().rstrip(b'\n') + b'\n'
    files['START-HERE.txt'] = (
        'MeshPilot ' + version + ' | Offline workbench\n\n'
        'Extract the entire folder. Open docs/index.html in a desktop browser.\n'
        'Try Examples > Orbit > Optimize automatically. Drag to orbit both meshes.\n'
        'Use Texture for a base-color preview. Check lighting and alpha separately.\n'
        'Save a copy and keep your originals. JPEG encoding is lossy.\n'
        'STL is unitless. Check scale and printability in a slicer.\n'
        'For six local guides open docs/glb-optimizer.html and select All tools.\n'
        'GitHub links require internet. No account, upload or server is required.\n'
        'Browser installation is available only on supported HTTPS browsers.\n'
        'MIT license. Source, CLI and optional Blender add-on at\n'
        'https://github.com/maisamakife1-ai/obj-preflight/releases/tag/v' + version + '\n'
    ).encode()
    with zipfile.ZipFile(dest, 'w') as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(folder + '/' + name, (2026, 12, 28, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as z:
        if z.testzip() or len(z.namelist()) != len(files):
            raise ValueError('Archive integrity check failed')
        for name, data in files.items():
            if z.read(folder + '/' + name) != data:
                raise ValueError(name)


class PackagedScripts(HTMLParser):
    """Check script tags without loading or executing the page."""

    def handle_starttag(self, tag, attrs):
        if tag == 'base':
            raise ValueError('Offline pages must not change the base URL')
        if tag != 'script':
            return
        sources = [value for key, value in attrs if key == 'src']
        if len(sources) != 1 or not sources[0]:
            raise ValueError('Expected one local script source')
        name = sources[0].partition('?')[0].removeprefix('./')
        if name not in NAMES or not name.endswith('.js'):
            raise ValueError('Script must be a packaged JavaScript file')


def check_scripts(html):
    parser = PackagedScripts()
    parser.feed(html)
    parser.close()


class OfflineTests(unittest.TestCase):
    def test_script_sources(self):
        check_scripts("<script src='./app.js?v=0.6.0'></script>")
        for html in ("<script SRC='https://example.invalid/unused.js'></script>",
                     '<script src=//example.invalid/app.js></script>',
                     '<script src="../app.js"></script>',
                     '<script>void 0</script>',
                     '<base href="https://example.invalid/">'):
            with self.subTest(html=html), self.assertRaises(ValueError):
                check_scripts(html)

    def test_local_shell(self):
        worker = (DOCS / 'sw.js').read_text()
        shell = re.search(r"const paths=\('([^']+)'", worker).group(1).split()
        self.assertEqual(set(shell), set(NAMES) - {'sw.js'})
        for name in NAMES:
            text = (DOCS / name).read_text()
            if name.endswith('.html'):
                check_scripts(text)
                self.assertIn('Content-Security-Policy', text)
                for url in re.findall(r'(?:href|src)="([^"]+)"', text):
                    u = urlsplit(url)
                    if u.scheme:
                        self.assertEqual(u.scheme, 'https')
                        self.assertIn(u.hostname, ['github.com', 'maisamakife1-ai.github.io'])
                        self.assertNotIn('src="' + url + '"', text)
                    elif u.path:
                        self.assertIn(u.path.removeprefix('./'), NAMES)
            if name.endswith('.js') and name != 'sw.js':
                self.assertNotRegex(text, r'\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|eval)\s*\(|document\.cookie')
        manifest = json.loads((DOCS / 'manifest.webmanifest').read_text())
        self.assertIn(manifest['icons'][0]['src'], NAMES)
        self.assertEqual(len(ET.parse(DOCS / 'sitemap.xml').getroot()), 9)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive(ROOT, Path(d) / 'offline.zip')


if __name__ == '__main__':
    archive(ROOT, ROOT / 'MeshPilot-v0.6.0.zip')
