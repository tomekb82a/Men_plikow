# PLIKI — portable przeglądarka i menedżer plików (styl HexBrain)

Stan: **etapy 1–3 zbudowane, etap 4 (paczka portable) w budowie — całość
czeka na test użytkownika.** Specyfikacja: `../PROMPT-PLIKI.md`.

## Uruchomienie

```bat
START.bat
python run.py --path C:\DATA_A
python run.py --no-window
```

Wszystkie dane wyłącznie w `.\PLIKI-dane\` obok programu
(ustawienia, ulubione, cache SQLite, miniatury, dziennik, klucze SSH,
stan Tailscale, token Google Drive). Nigdy `%APPDATA%`.

## Funkcje

- Widoki Tarcza i Pływające pliki (Koło / Według filtra), sortowanie,
  filtr `/`, prawdziwe miniatury, wielkość katalogów w tle.
- Ukryty panel 2: klik zamienia panele animacją, przeciągnij i upuść
  na skrót kopiuje, Shift+upuść przenosi, Tab zamienia panele.
- Operacje Total Commander: F5 kopiuj, F6 przenieś, F2 zmień nazwę,
  F7 nowy katalog, F8 kasuj (lokalnie do Kosza, SSH po potwierdzeniu),
  zaznaczanie Ctrl/Shift, kolejka z pauzą, ETA, konfliktami nazw
  i dziennikiem `PLIKI-dane\journal.jsonl`.
- Połączenia: SSH/SFTP (stanowisko3, NAS1; paramiko + PySocks, dwa kanały,
  hasło niezapisywane, klucz ED25519 generowany w programie),
  Google Drive (kreator własnego klienta OAuth, logowanie w przeglądarce),
  Tailscale (sidecar `bin\ts-proxy.exe` z tsnet albo ręczne proxy SOCKS5;
  wylogowanie usuwa klucze). Brak VNC.
- Ulubione dla katalogów lokalnych, SSH i Google Drive.

## Budowa paczki portable

```bat
build.bat
```
Wynik: `dist\PLIKI\PLIKI.exe` + foldery obok (onedir, bez instalatora,
bez praw administratora). Sidecar Tailscale: `bin\ts-proxy\Zbuduj-ts-proxy.bat`
(wymaga Go); bez niego działa tryb ręcznego proxy.

## Testy

```bat
python -m unittest discover -s tests -v
```
