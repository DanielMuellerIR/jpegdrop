"""Quellpakete müssen ihre Prüfsummen erfüllen und vorhandene Ziele schützen."""
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from tools.collect_licenses import collect
from tools.package_sources import package_sources, verify_package


class DependencySourceTests(unittest.TestCase):
    def test_bundled_license_overview_links_to_packaged_files(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as work:
            app = Path(work) / "JPEGdrop.app"
            collect(repo, app)
            licenses = app / "Contents/Resources/Licenses"
            links = re.findall(r"\]\(([^)#]+)\)", (licenses / "README.md").read_text(encoding="utf-8"))
            self.assertIn("JPEGdrop-MIT.txt", links)
            for link in links:
                if "://" not in link:
                    self.assertTrue((licenses / link).is_file(), link)
            self.assertEqual((licenses / "JPEGdrop-MIT.txt").read_bytes(), (repo / "LICENSE").read_bytes())

    def test_checked_archive_and_notices_are_packaged_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            licenses = root / 'licenses'
            licenses.mkdir()
            data = b'corresponding library source archive'
            sources = [{'name': 'library', 'version': '1.0', 'url': 'https://example.com/library.tar.gz',
                        'sha256': hashlib.sha256(data).hexdigest()}]
            (licenses / 'sources.json').write_text(json.dumps(sources))
            (licenses / 'NOTICE.txt').write_text('required notice')
            output = root / 'dist/sources.tar.gz'
            with patch('tools.package_sources.urllib.request.urlopen', return_value=io.BytesIO(data)):
                digest = package_sources(root, output)
            self.assertEqual(digest, hashlib.sha256(output.read_bytes()).hexdigest())
            verify_package(root, output)
            (licenses / 'NOTICE.txt').write_text('changed notice')
            with self.assertRaises(ValueError):
                verify_package(root, output)
            with tarfile.open(output) as archive:
                self.assertEqual(archive.extractfile('library-1.0.tar.gz').read(), data)
                self.assertEqual(archive.extractfile('Licenses/NOTICE.txt').read(), b'required notice')
            before = output.read_bytes()
            with patch('tools.package_sources.urllib.request.urlopen') as download, self.assertRaises(ValueError):
                package_sources(root, output)
            download.assert_not_called()
            self.assertEqual(output.read_bytes(), before)

    def test_wrong_hash_leaves_no_source_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'licenses').mkdir()
            (root / 'licenses/sources.json').write_text(json.dumps([{'name': 'library', 'version': '1',
                'url': 'https://example.com/library.tar.gz', 'sha256': '0' * 64}]))
            output = root / 'sources.tar.gz'
            with patch('tools.package_sources.urllib.request.urlopen', return_value=io.BytesIO(b'corrupt')), self.assertRaises(ValueError):
                package_sources(root, output)
            self.assertFalse(output.exists())
            self.assertFalse(list(root.glob('.jpegdrop-sources-*')))

    def test_avif_embed_replaces_symlink_files_without_following_them(self):
        from tools import build_avif

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / "cache"
            cache.mkdir()
            bundle = root / "Example.app"
            frameworks = bundle / "Contents/Frameworks"
            frameworks.mkdir(parents=True)
            licenses = bundle / "Contents/Resources/Licenses"
            licenses.mkdir(parents=True)
            outside = root / "outside"
            outside.write_bytes(b"untouched")

            for location, names in ((frameworks, (build_avif.LIBRARY,)), (licenses, build_avif.LICENSES.values())):
                for name in names:
                    (cache / name).write_bytes(b"build artifact")
                    (location / name).symlink_to(outside)

            with patch.object(build_avif, "CACHE", cache):
                build_avif.embed(bundle)
            self.assertEqual(outside.read_bytes(), b"untouched")
            self.assertEqual((frameworks / build_avif.LIBRARY).read_bytes(), b"build artifact")
            self.assertFalse((frameworks / build_avif.LIBRARY).is_symlink())
            self.assertFalse(any(file.is_symlink() for file in licenses.iterdir()))

    def test_avif_embed_rejects_directory_outside_bundle(self):
        from tools import build_avif

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            bundle = root / "Example.app"
            contents = bundle / "Contents"
            contents.mkdir(parents=True)
            (contents / "Frameworks").symlink_to(outside, target_is_directory=True)

            with self.assertRaisesRegex(ValueError, "außerhalb des Bundles"):
                build_avif.embed(bundle)
            self.assertFalse(list(outside.iterdir()))

    def test_jxl_bundle_sources_do_not_reuse_the_development_tree(self):
        from tools import build_jxl

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            downloads = root / "downloads"
            downloads.mkdir()
            workspace = root / "bundle-build"
            workspace.mkdir()
            package = build_jxl.Source("example/libjxl", "refs/tags/v1", "")
            archive_path = downloads / f"{package.directory}.tar.gz"
            expected = b"verified source"
            with tarfile.open(archive_path, "w:gz") as archive:
                item = tarfile.TarInfo(f"{package.directory}/code.cc")
                item.size = len(expected)
                archive.addfile(item, io.BytesIO(expected))
            package = package._replace(sha256=build_jxl.sha256(archive_path))

            with patch.object(build_jxl, "CACHE", root), patch.object(build_jxl, "LIBJXL", package), patch.object(build_jxl, "DEPENDENCIES", ()):
                development_source = build_jxl.prepare_sources()
                (development_source / "code.cc").write_bytes(b"local edit")
                bundle_source = build_jxl.prepare_sources(workspace)

            self.assertEqual((bundle_source / "code.cc").read_bytes(), expected)
            self.assertEqual((development_source / "code.cc").read_bytes(), b"local edit")


if __name__ == '__main__':
    unittest.main()
