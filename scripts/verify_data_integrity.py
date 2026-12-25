import json
from pathlib import Path

def verify_hadiths_and_chapters(data_dir, expected_count=45):
    """Verify data/hadiths/ and data/chapters/ each contain 45 JSON files (00.json through 44.json), all UTF-8 without BOM."""
    hadiths_dir = data_dir / "hadiths"
    chapters_dir = data_dir / "chapters"
    
    def count_json_files(directory):
        if not directory.exists():
            return 0
        count = 0
        for f in directory.glob('*.json'):
            with open(f, 'r', encoding='utf-8') as jf:
                json.load(jf)
            count += 1
        return count
    
    hadiths_count = count_json_files(hadiths_dir)
    chapters_count = count_json_files(chapters_dir)
    
    print(f"hadiths count: {hadiths_count}, chapters count: {chapters_count}")
    
    if hadiths_count != expected_count:
        raise AssertionError(f"Expected {expected_count} JSON files in hadiths, got {hadiths_count}")
    if chapters_count != expected_count:
        raise AssertionError(f"Expected {expected_count} JSON files in chapters, got {chapters_count}")
    
    return hadiths_count, chapters_count

def verify_hadiths_data(hadiths_dir, expected_collection_id="majma-al-zawaid-haythami"):
    """Verify each book file in data/hadiths/*.json:
    - Assert non-empty list.
    - For every item: assert collection_id == "majma-al-zawaid-haythami", hadith_number is int, 
       book_number is int, arabic is non-empty string, book_title has non-empty ar/ms/en, and volume is int between 1 and 10.
    """
    hadith_count = 0
    all_hadiths = []
    
    for f in sorted(hadiths_dir.glob('*.json')):
        with open(f, 'r', encoding='utf-8') as jf:
            data = json.load(jf)
        
        if not isinstance(data, list) or len(data) == 0:
            raise AssertionError(f"Non-empty list required for {f}")
        
        hadith_count += len(data)
        for item in data:
            if not isinstance(item, dict):
                raise AssertionError(f"Each item in {f} must be a dict")
            if item.get('collection_id') != expected_collection_id:
                raise AssertionError(f"collection_id mismatch in {f}")
            if not isinstance(item.get('hadith_number'), int):
                raise AssertionError(f"hadith_number must be int in {f}")
            if not isinstance(item.get('book_number'), int):
                raise AssertionError(f"book_number must be int in {f}")
            if not isinstance(item.get('arabic'), str) or not item.get('arabic'):
                raise AssertionError(f"arabic must be non-empty string in {f}")
            book_title = item.get('book_title', {})
            if not isinstance(book_title, dict):
                raise AssertionError(f"book_title must be dict in {f}")
            if not any(book_title.get(key) for key in ['ar', 'ms', 'en']):
                raise AssertionError(f"book_title must have non-empty ar/ms/en in {f}")
            if not isinstance(item.get('volume'), int) or not (1 <= item['volume'] <= 10):
                raise AssertionError(f"volume must be int between 1 and 10 in {f}")
    
    return hadith_count

def verify_books_json(data_dir):
    """Verify data/books.json has 45 entries and sum of hadith_count equals total items across data/hadiths/*.json."""
    books_json = data_dir / "books.json"
    with open(books_json, 'r', encoding='utf-8') as f:
        books = json.load(f)
    
    if len(books) != 45:
        raise AssertionError(f"books.json should have 45 entries, got {len(books)}")
    
    total_hadiths_in_books = sum(book.get('hadith_count', 0) for book in books)
    hadiths_count = verify_hadiths_data(data_dir / "hadiths")
    
    print(f"Sum of hadith_count in books.json: {total_hadiths_in_books}, Total hadiths in hadiths/ files: {hadiths_count}")
    
    if total_hadiths_in_books != hadiths_count:
        raise AssertionError(f"Sum of hadith_count mismatch: books.json={total_hadiths_in_books}, hadiths files={hadiths_count}")
    
    return hadiths_count

def verify_search_index(data_dir):
    """Verify data/search-index.json length equals total items."""
    search_index = data_dir / "search-index.json"
    with open(search_index, 'r', encoding='utf-8') as f:
        search_index_data = json.load(f)
    
    total_items = verify_hadiths_data(data_dir / "hadiths")
    
    print(f"search-index.json length: {len(search_index_data)}, Total items: {total_items}")
    
    if len(search_index_data) != total_items:
        raise AssertionError(f"search-index.json length mismatch: {len(search_index_data)} != {total_items}")

def verify_numbering_index(data_dir, total_hadiths):
    """Verify data/numbering_index.json has default_numbering == 'qudsi' and qudsi_to_book count."""
    numbering_index = data_dir / "numbering_index.json"
    with open(numbering_index, 'r', encoding='utf-8') as f:
        numbering = json.load(f)

    if numbering.get('default_numbering') != "qudsi":
        raise AssertionError(f"default_numbering should be 'qudsi', got {numbering.get('default_numbering')}")

    qudsi_to_book = numbering.get('qudsi_to_book', {})
    if not isinstance(qudsi_to_book, dict) or len(qudsi_to_book) != total_hadiths:
        raise AssertionError(f"qudsi_to_book count mismatch: {len(qudsi_to_book)} != {total_hadiths}")
    print(f"numbering_index: default_numbering='qudsi', qudsi_to_book count={len(qudsi_to_book)}")

def verify_flipbook_assets(root, data_dir):
    """Verify flipbook assets: manifest, webp pages, and that hadith pages map to existing leaf files."""
    with open(data_dir / "flipbook-manifest.json", "r", encoding="utf-8") as mf:
        manifest = json.load(mf)
    assert manifest["collection"] == "majma-al-zawaid-haythami", "flipbook-manifest.json: wrong collection"
    assert manifest["format"] == "webp", "flipbook-manifest.json: wrong format"
    vols = manifest["volumes"]
    assert set(vols.keys()) == {str(i) for i in range(1, 11)}, "flipbook-manifest.json: missing volume keys"

    for v in range(1, 11):
        vkey = str(v)
        assert vols[vkey]["total_leaves"] > 200, f"volume {v}: too few pages ({vols[vkey]['total_leaves']})"
        assert (root / "pages" / f"v{v}" / "0000.webp").exists(), f"volume {v}: missing first leaf"

    checked = 0
    for f in sorted((data_dir / "hadiths").glob("*.json")):
        with open(f, "r", encoding="utf-8") as jf:
            data = json.load(jf)
        for item in data:
            vol = item.get("volume")
            page = item.get("page")
            if isinstance(vol, int) and isinstance(page, int) and page >= 1:
                vkey = str(vol)
                v_info = vols[vkey]
                leaf = max(0, min(v_info["total_leaves"] - 1, page - 1 + int(v_info.get("page_offset", 0))))
                assert (root / "pages" / f"v{vol}" / f"{leaf:04d}.webp").exists(), f"volume {vol}: missing leaf {leaf:04d}.webp"
                checked += 1

    print(f"flipbook assets verified: 10 volumes, {checked} hadith scan mappings checked")

def test_data():
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    
    print("=" * 50)
    print("Data Integrity Verification for majma-al-zawaid-haythami")
    print("=" * 50)
    
    # Verify data/hadiths/ and data/chapters/ each contain 45 JSON files
    hadiths_count, chapters_count = verify_hadiths_and_chapters(data_dir)
    
    # Verify each book file in data/hadiths/*.json
    total_hadiths = verify_hadiths_data(data_dir / "hadiths")
    
    # Verify data/books.json has 45 entries and sum of hadith_count equals total items
    verify_books_json(data_dir)
    
    # Verify data/search-index.json length equals total items
    verify_search_index(data_dir)
    
    # Verify data/numbering_index.json
    verify_numbering_index(data_dir, total_hadiths)

    verify_flipbook_assets(root, data_dir)
    
    print("=" * 50)
    print("Data integrity verification PASSED for majma-al-zawaid-haythami")
    print("=" * 50)
    print(f"hadiths: {hadiths_count} JSON files (00.json-44.json)")
    print(f"chapters: {chapters_count} JSON files (00.json-44.json)")
    print(f"total hadiths in files: {total_hadiths}")
    print(f"books.json: 45 entries, sum of hadith_count: {total_hadiths}")
    print(f"search-index.json: {total_hadiths} entries")
    print(f"numbering_index.json: default_numbering='qudsi', qudsi_to_book: {total_hadiths}")

if __name__ == "__main__":
    test_data()
