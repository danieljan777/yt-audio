# yt-audio

**Domowa płytoteka z YouTube:** wklejasz link, dostajesz plik audio z okładką i tagami, a potem słuchasz go w przeglądarce.

*A self-hosted web app that saves audio from YouTube into a tagged music library and plays it in the browser. Polish UI.*

Inne wersje: [Windows](https://github.com/danieljan777/yt-audio-windows) · [Android](https://github.com/danieljan777/yt-audio-android)

## Możliwości

- **Pobieranie** najlepszej dostępnej ścieżki audio, bez ponownego kodowania
- **Tagi i okładki** oraz nazwy plików w formacie `Wykonawca - Tytuł`
- **Playlisty:** wybór utworów, odsłuch przed pobraniem
- **Kolekcja** z wyszukiwarką i odtwarzaczem
- **Radio** z podobnymi utworami, dobieranymi przez YouTube
- **Dostęp z telefonu** w sieci domowej, chroniony hasłem
- **Cotygodniowa aktualizacja** `yt-dlp`

## Wymagania

- Linux z `systemd` (tylko ten wariant instalacji jest opisany)
- Python 3.10 lub nowszy z modułem `venv`
- [ffmpeg](https://ffmpeg.org/)
- [Node.js](https://nodejs.org/) (potrzebuje go `yt-dlp`)
- `git`

Ubuntu / Debian:

```bash
sudo apt install git python3-venv ffmpeg nodejs
```

`yt-dlp` wymaga w miarę nowego Node.js. Jeśli pobieranie nie działa, zainstaluj aktualną wersję ze strony projektu.

## Instalacja

```bash
git clone https://github.com/danieljan777/yt-audio.git
cd yt-audio
./install.sh
```

Skrypt tworzy środowisko `.venv`, instaluje zależności i uruchamia usługę. Potem otwórz <http://127.0.0.1:8765>.

Folder `yt-audio` musi zostać tam, gdzie go zainstalowano (ścieżka nie może zawierać spacji). Po przeniesieniu usuń `.venv` i uruchom `./install.sh` ponownie.

### Uruchomienie bez usługi

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app:app --port 8765
```

## Konfiguracja

### Dostęp z innych urządzeń w sieci domowej

1. Ustaw hasło:

   ```bash
   mkdir -p data && (umask 077; echo 'twoje-haslo' > data/password)
   ```

2. Uruchom instalator z adresem komputera w sieci:

   ```bash
   ./install.sh --lan 192.168.1.10
   ```

3. Na telefonie otwórz `http://192.168.1.10:8765`. Nazwa użytkownika może być dowolna.

Bez hasła aplikacja przyjmuje połączenia tylko z tego komputera. Połączenie nie jest szyfrowane (HTTP), więc **nie wystawiaj aplikacji do internetu**.

### Playlisty prywatne, polubione i „Mój miks”

Te funkcje korzystają z ciasteczek przeglądarki, w której jesteś zalogowany do YouTube:

```bash
./install.sh --browser chrome
```

Możliwe są m.in. `chrome`, `brave`, `chromium` i `firefox`. Aplikacja działa wtedy w imieniu Twojego konta, a YouTube może ograniczyć konto, z którego pobiera się dużo.

Opcje `--lan` i `--browser` można łączyć. Każde uruchomienie instalatora zapisuje ustawienia od nowa, więc podawaj wszystkie potrzebne.

## Gdzie są dane

| Co | Gdzie |
|---|---|
| Pobrana muzyka | `~/Muzyka` |
| Kolejka, historia pobrań, hasło | `data/` w folderze projektu |

## Obsługa

```bash
systemctl --user status yt-audio     # stan
journalctl --user -u yt-audio -f     # logi
git pull && ./install.sh             # aktualizacja (z tymi samymi opcjami)
```

Odinstalowanie (muzyka zostaje):

```bash
systemctl --user disable --now yt-audio yt-audio-update.timer
rm -r ~/.config/systemd/user/yt-audio*
systemctl --user daemon-reload
```

## Testy

Testy potrzebują `ffmpeg`.

```bash
.venv/bin/pip install pytest httpx2
.venv/bin/pytest
```

## Zastrzeżenie

Projekt do użytku osobistego. Pobieraj tylko treści, do których masz prawo. Pobieranie z YouTube może naruszać jego regulamin; odpowiedzialność za sposób użycia spoczywa na użytkowniku. Projekt nie jest powiązany z YouTube ani Google.

## Licencja

Kod: [MIT](LICENSE). Krój Bricolage Grotesque: [SIL Open Font License](static/fonts/OFL.txt).
