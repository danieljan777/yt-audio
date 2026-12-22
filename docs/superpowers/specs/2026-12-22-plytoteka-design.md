# Płytoteka: nowy wygląd yt-audio

## Po co
Aplikacja ma przyciągać wzrok i wyglądać jak dopracowany, płatny produkt. Służy do budowania
prywatnej kolekcji muzyki, więc kolekcja (okładki) jest na pierwszym planie.
Najpierw Linux; po akceptacji port na Windows jako wersja 1.1.0 (2026-12-22).

## Cele
- Widok „Kolekcja”: siatka okładek albumów z folderu muzyki; po kliknięciu lista utworów albumu.
- Szukanie w kolekcji po tytule, wykonawcy i albumie.
- Pole na link i postęp pobierania widoczne w każdym widoku.
- Widoki „Pobieranie” (kolejka, błędy) i „Playlisty” (z miniaturą przy utworze;
  przeglądarka pobiera ją z i.ytimg.com, bez nagłówka Referer).
- Telefon: panel boczny zmienia się w pasek na dole.

## Poza zakresem
- Edycja tagów, usuwanie plików, własne listy odtwarzania, korektor, pamiętanie pozycji.
- Widok „Ustawienia” na Linuksie (dojdzie przy porcie na Windows, gdzie już istnieje).

## Odtwarzacz (dodany po obejrzeniu podglądu)
- Pasek na dole: okładka, tytuł, losowa kolejność, poprzedni/odtwórz/następny, pozycja, głośność.
- Kliknięcie płyty gra jej utwory, potem kolejne płyty z kolekcji; albumy z wieloma utworami
  mają przycisk z listą.
- GET /track/{id} (Range), identyfikator nadaje serwer. Sterowanie z ekranu blokady (Media Session).
- Płyta grającego albumu wysuwa się i kręci.

## Wygląd
- Tło bakłażanowe #22172f, panele #2d1f3e i #382849, tekst #f3edf8, drugorzędny #b6a6c8,
  akcent musztardowy #f2b441 (tylko: główny przycisk, aktywny widok, postęp).
- Font nagłówków: Bricolage Grotesque (OFL), plik w static/ razem z licencją; reszta systemowa.
  Bez zasobów z sieci.
- Album bez okładki dostaje kafel w kolorze wyliczonym z nazwy, z tytułem.
- Jeden efekt ruchu: z okładki albumu wysuwa się płyta po najechaniu lub po fokusie.
  Wyłączony przy prefers-reduced-motion.

## Jak
- library.py: czyta folder muzyki (Wykonawca/Album/Utwór), tagi i okładki przez mutagen
  (już zainstalowany z yt-dlp). Bez bazy; wynik pamiętany, odświeżany gdy zmieni się plik.
- GET /library (albumy z utworami) i GET /cover/{id}; to samo logowanie co reszta.
  Identyfikator okładki to skrót nadany przez serwer, nigdy ścieżka od klienta.
- static/index.html, app.css, app.js: czysty HTML/CSS/JS, tytuły tylko przez textContent.
- Praca w osobnym katalogu /home/dj/Projekty/yt-audio-plytoteka (gałąź feat/plytoteka),
  podgląd na porcie 8766. Działająca usługa na 8765 zmienia się dopiero po akceptacji i scaleniu.

## Rozważone warianty
- A Płytoteka (wybrany): pokazuje kolekcję; wymaga nowej funkcji czytającej bibliotekę.
- B Sprzęt hi-fi: charakterystyczny, sam wygląd.
- C Jasne studio: najczytelniejszy, najmniej wyróżniający się.

## Odsłuch z playlisty (1.2.0)
Podejścia: (A) przekazywanie dźwięku z YouTube przez serwer, bez zapisu; (B) tylko utwory już
pobrane. Wybrane przez użytkownika: A, bo pozwala posłuchać przed pobraniem.
- GET /stream/{id filmu}: adres z yt-dlp (pamiętany godzinę), zakresy po 2 MB.
- Utwór już pobrany (tag purl) gra z dysku.
- Przycisk ▶ przy utworze; po nim następne z playlisty. Zaznaczanie bez zmian.
