import json
import os
import re
from pathlib import Path

def is_utf8_no_bom(file_path):
    """Check if file is UTF-8 without BOM."""
    if file_path.suffix in ['.git', '.gitignore'] or '.git' in str(file_path):
        return True  # Skip git files
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
            if content.startswith(b'\xef\xbb\xbf'):
                return False
            try:
                content.decode('utf-8')
            except UnicodeDecodeError:
                return False
    except:
        pass
    return True

def test_project():
    root = Path(__file__).resolve().parent.parent
    
    # Check required files exist and are non-empty (except .nojekyll)
    required_files = [
        'index.html', '404.html', 'flipbook.html', 'AGENTS.md', '.nojekyll', 'manifest.webmanifest',
        'sw.js', 'icon.svg', 'robots.txt', 'sitemap.xml', 'js/app.js', 'js/i18n.js', 'js/flipbook.js',
        'css/main.css', 'css/flipbook.css', 'data/books.json', 'data/collection.json',
        'data/search-index.json', 'data/numbering_index.json', 'data/flipbook-manifest.json',
        'data/editions/manifest.json', 'assets/og-banner.jpg',
        'assets/logo.svg', 'assets/logo-mark.svg', 'assets/icon-192.png', 'assets/icon-512.png'
    ]
    
    missing = []
    empty_files = []
    for f in required_files:
        fp = root / f
        if not fp.exists():
            missing.append(f)
        elif f != '.nojekyll' and fp.stat().st_size == 0:
            empty_files.append(f)
    
    if missing:
        raise AssertionError(f"Missing files: {missing}")
    if empty_files:
        raise AssertionError(f"Empty files (except .nojekyll): {empty_files}")
    
    # Check UTF-8 without BOM across source, config, and data files (plus sample OG pages)
    checked_exts = {'.html', '.js', '.css', '.json', '.md', '.py', '.svg', '.xml', '.txt'}
    for file_path in root.iterdir():
        if file_path.is_file() and file_path.suffix in checked_exts:
            if not is_utf8_no_bom(file_path):
                raise AssertionError(f"File with BOM or non-UTF-8: {file_path}")
    for sub in ('js', 'css', 'data', 'scripts', 'assets'):
        sub_dir = root / sub
        if sub_dir.is_dir():
            for file_path in sub_dir.rglob('*'):
                if file_path.is_file() and file_path.suffix in checked_exts:
                    if not is_utf8_no_bom(file_path):
                        raise AssertionError(f"File with BOM or non-UTF-8: {file_path}")
    for sample_og in ('0', '1', '18776'):
        og_file = root / sample_og / 'index.html'
        assert og_file.exists(), f"Missing static OG page: {og_file}"
        assert is_utf8_no_bom(og_file), f"Invalid UTF-8 in {og_file}"
    
    # Scan js/, css/, index.html, 404.html for forbidden "github.com" links and absolute root paths
    forbidden_paths = ['href="/', 'src="/', "fetch('/", 'fetch("/', "github.com"]
    forbidden_files = ['js/', 'css/', 'index.html', '404.html', 'flipbook.html']
    
    for file_path in forbidden_files:
        fp = root / file_path
        if file_path.endswith('/'):
            fp = root / file_path
            if fp.is_dir():
                for f in fp.rglob('*'):
                    if f.is_file() and f.suffix.lower() in ['.html', '.js', '.css', '.py']:
                        with open(f, 'r', encoding='utf-8', errors='ignore') as ff:
                            content = ff.read()
                            for forbidden in forbidden_paths:
                                if forbidden in content:
                                    raise AssertionError(f"Forbidden path in {f}: {forbidden}")
        else:
            with open(fp, 'r', encoding='utf-8', errors='ignore') as ff:
                content = ff.read()
                for forbidden in forbidden_paths:
                    if forbidden in content:
                        raise AssertionError(f"Forbidden path in {fp}: {forbidden}")
    
    # Verify index.html contains 'src="./js/app.js"'
    index_html = root / 'index.html'
    with open(index_html, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        if 'src="./js/app.js"' not in content:
            raise AssertionError("index.html does not contain src='./js/app.js'")
    
    # Verify data/collection.json has collection == "majma-al-zawaid-haythami", total_books == 45, and total_hadiths > 18000
    collection_json = root / 'data' / 'collection.json'
    with open(collection_json, 'r', encoding='utf-8') as f:
        collection = json.load(f)
    if collection['collection'] != "majma-al-zawaid-haythami":
        raise AssertionError(f"collection mismatch: {collection['collection']}")
    if collection['total_books'] != 45:
        raise AssertionError(f"total_books mismatch: {collection['total_books']}")
    if not (collection['total_hadiths'] > 18000):
        raise AssertionError(f"total_hadiths not > 18000: {collection['total_hadiths']}")
    
    print("Project verification PASSED for majma-al-zawaid-haythami.")
    print(f"Required files checked: {len(required_files)}")
    print(f"UTF-8 without BOM verification: {len(checked_exts)} file types")
    print(f"Forbidden path scan: js/, css/, index.html, 404.html")
    print(f"index.html src check: src='./js/app.js' found")
    print(f"collection.json: collection='majma-al-zawaid-haythami', total_books=45, total_hadiths={collection['total_hadiths']}")

if __name__ == "__main__":
    test_project()
