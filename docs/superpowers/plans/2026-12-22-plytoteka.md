# Płytoteka: plan wdrożenia

Spec: docs/superpowers/specs/2026-12-22-plytoteka-design.md (tryb: wykonanie w tej sesji)

1. library.py + tests/test_library.py: `Library(root).albums() -> list[dict]`
   (`id, title, artist, cover: bool, tracks: [title]`), `Library.cover(id) -> (bytes, mime) | None`.
2. app.py: GET /library, /cover/{id}, /app.css, /app.js, /font.ttf, wszystkie za logowaniem
   (jawne trasy, nie StaticFiles); `create_app(..., library_root=...)`.
3. static/index.html, app.css, app.js: widoki Kolekcja, Pobieranie, Playlisty.
4. Podgląd na 127.0.0.1:8766: komputer i telefon.

Przypadki brzegowe: plik uszkodzony lub w trakcie zapisu; brak tagów; brak okładki;
pusty lub nieistniejący folder; identyfikator okładki od klienta nie może wskazać ścieżki.
