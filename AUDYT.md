# Audyt PLIKI vs założenia (2026-12-27)

## Checklista akceptacji

- [x] Start bez instalatora i bez admina; dane wyłącznie w `.\PLIKI-dane\`
  obok exe (test exe: folder powstał obok `PLIKI.exe`, API bez tokenu = 403).
- [x] Tarcza: pierścień folderów, etykiety z wielkością, siatka kwadratowych
  miniaturek, pasek podglądu (zrzut na prawdziwym `C:\DATA_A`).
- [x] Pływające pliki: Koło / Według filtra, kropkowane linie, sortowanie,
  filtr nazwy i typu; po poprawce Tomka pliki stoją w miejscu
  (ruch tylko jako opcja w ustawieniach, domyślnie wyłączony).
- [x] Jeden klik: katalog się otwiera, plik otwiera się w oknie 3/4 ekranu
  (zdjęcie, wideo z przewijaniem Range, audio, PDF, tekst do 256 KB);
  Ctrl/Shift+klik tylko zaznacza. Ścieżka, przycisk Wstecz, Backspace
  i boczny przycisk myszy cofają.
- [x] Hover: karta właściwości (rozmiar, rozszerzenie, typ, utworzony,
  zmieniony, ścieżka, opis).
- [x] Miniatury prawdziwej zawartości w 512 px: obraz, tekst/kod, CSV, ZIP,
  PDF (PyMuPDF), wideo klatka i audio fala przez ffmpeg, gdy jest dostępny;
  katalog pokazuje wielkość liczoną w tle, cache WebP+SQLite, czyszczenie
  cache w ustawieniach.
- [x] Napędy, klikalna ścieżka, ulubione (dodawanie, prawy klik usuwa,
  przeciąganie zmienia kolejność) dla local/SSH/Google Drive.
- [x] Panel 2 ukryty; klik zamienia panele animacją; drag&drop na skrót
  kopiuje, Shift przenosi, Tab zamienia.
- [x] F5/F6/F2/F7/F8, kolejka z postępem/ETA/pauzą/usuwaniem/konfliktami,
  kasowanie lokalne do Kosza, SSH po potwierdzeniu, dziennik journal.jsonl.
  Testy kolejki: kopiowanie katalogu, przenoszenie, konflikt-zmień nazwę,
  błąd nie zatrzymuje kolejki, pauza/usuwanie.
- [x] Bezpieczeństwo: nasłuch tylko 127.0.0.1 z tokenem sesji, brak VNC,
  brak %APPDATA%, walidacja nazw (path traversal), hasła SSH niezapisywane,
  ostrzeżenie o folderze PLIKI-dane, wylogowanie Tailscale kasuje klucze.
- [~] SFTP: kod + test na mocku; test na żywo do stanowisko3 nie doszedł
  do skutku (połączenie przez proxy środowiska przerwane, zgoda na akcję
  wygasła) — do ponowienia za zgodą Tomka albo przy jego logowaniu w programie.
- [~] Google Drive: kreator własnego OAuth + test na mocku API; na żywo
  wymaga własnego klienta OAuth Tomka.
- [x] Tailscale sidecar: `bin\ts-proxy.exe` zbudowany portable Go 1.23.4
  na stanowisko3 (27,2 MB, w paczce), start przetestowany — generuje link
  logowania; samo zalogowanie do tailnetu wymaga zatwierdzenia przez
  Tomka w przeglądarce. Stan testowy po teście usunięty.
- [~] Okno pywebview po dwukliku w exe: exe zweryfikowane w trybie serwera
  i UI w Edge; samo okno do potwierdzenia przez Tomka.

## Testy

16 testów jednostkowych (16/16 lokalnie,
15/16 + 1 pominięty brak ffmpeg na stanowisko3) (etap 1, kolejka/konflikty, Tailscale status,
kreator Google Drive, audyt bezpieczeństwa, miniatura wideo ffmpeg,
Google Drive i SFTP na mockach) — wynik w raporcie końcowym.

## Rozeznanie rynku (internet, 2026-12-27)

- Klasyczne dwupanelowe menedżery to dojrzały, zatłoczony rynek:
  Total Commander, Double Commander (darmowy), Directory Opus, XYplorer,
  OneCommander, Files. Konkurowanie funkcjami 1:1 nie ma sensu.
- Nowa nisza przestrzenna/graficzna rośnie: UltraExplorer (zoomowalna mapa
  katalogów), BANG (3D galaktyki plików, Python+WebView2 jak PLIKI),
  Treemapolis (3D treemap). Widać zapotrzebowanie na „mapę plików”.
- Nisza homelab/Tailscale/NAS też rośnie: Taildrop, Ferry (dwupanelowy
  menedżer NAS/SFTP/SMB przez Tailscale), Owldrop.
- Pozycja PLIKI: portable bez instalacji + ukryty panel 2 + tarcza/koło
  w stylu HexBrain + kolejka TC + SFTP/Google Drive/Tailscale w jednym.
  Sens udostępniania: tak, jako darmowa aplikacja niszowa/open source
  dla homelab i fanów graficznych menedżerów; nie jako płatny konkurent
  Directory Opus/Total Commandera. Warunki przed publikacją: podpis kodu
  (SmartScreen), mniejszy rozmiar paczki, wersja angielska, strona/GitHub
  z filmem demo, testy na czystym Windows.
