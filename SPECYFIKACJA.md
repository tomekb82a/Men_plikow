# PROMPT: PLIKI.exe — portable przeglądarka plików w stylu HexBrain

Zbuduj program okienkowy na Windows o nazwie roboczej **PLIKI.exe**: przeglądarkę i menedżer plików w stylu graficznym strony https://hexbrainai.com/?view=programs (widok Programs oraz widok szczegółów z pływającymi węzłami). Program ma być **całkowicie portable, bez instalacji**: jeden plik `.exe`, bez instalatora, bez praw administratora, bez usługi Windows i bez sterownika VPN. Wszystkie dane programu (ustawienia, klucze, tokeny, pamięć podręczna miniaturek) trzyma w folderze obok `.exe`, np. `PLIKI-dane\`, żeby dało się go nosić np. na pendrive. Język interfejsu: polski, konkretny i prosty, bez zbędnego żargonu.

## 1. Wygląd (styl HexBrain)

- Ciepłe, prawie czarne tło w odcieniu oliwkowo-brązowym, ok. `#13130E`–`#171711`.
- Tekst kremowy ok. `#F1E9D8`, tekst drugorzędny szarobeżowy ok. `#9B9688`, linie włosowate szarobrązowe ok. `#6F6A5E` / `#4A473E`.
- Akcent pomarańczowy ok. `#E86A33`, używany oszczędnie: kropki, zaznaczenie, aktywny element, pasek postępu.
- Krój monospace/techniczny o równej szerokości znaków. Tytuł programu `P L I K I` wielkimi literami z dużym odstępem między literami, obok mały znak jak słońce/zębatka z promieniami.
- Elementy sterujące jako ciemne „chipy” z lekkim zaokrągleniem (ok. 6–8 px), aktywny chip jasnokremowy z ciemnym tekstem. Bez grubych ramek, cieni i gradientów; hierarchia budowana jasnością i wielkością, nie kolorem.
- W czterech rogach okna maleńkie przygaszone znaki `+` (znaczniki jak na stronie).
- W tle mozaika małych kwadratów (pikseli) o różnej jasności, gęstsza przy krawędziach, rzadsza w środku — jak na zrzucie widoku szczegółów HexBrain.
- Kolorowe mają być głównie miniaturki plików; sam interfejs jest monochromatyczny, ciepły i przygaszony.

## 2. Układ okna (od góry)

1. **Pasek główny:** przełącznik widoku `1 · Tarcza` / `2 · Pływające pliki`, na środku tytuł `P L I K I`, po prawej status `Tailscale: połączony/rozłączony`, znacznik `portable` i przyciski okna (minimalizuj, maksymalizuj, zamknij).
2. **Pasek układu i panelu 2:** `UKŁAD: Koło | Według filtra`, `SORTUJ: data | rozmiar | nazwa | typ`, a po prawej szeroki, pomarańczowo obrysowany skrót ukrytego drugiego panelu, np. `⇄ Panel 2: NAS1\backup — upuść tu = kopiuj`.
3. **Pasek nawigacji:** przyciski napędów lokalnych, np. `C:` `D:` `E:` (tylko istniejące napędy), połączenia `stanowisko3 · SSH`, `NAS1 · SSH` ze wskaźnikiem połączenia, przycisk `Tailscale ⚙` (konfiguracja), a obok **ścieżka drzewa**, w którym użytkownik się znajduje, np. `C:\ › DATA_A › projekty`. Każdy segment ścieżki jest klikalny i przeskakuje do tego katalogu.
4. **Pasek ulubionych:** zakładka/pasek `★ ULUBIONE` z przypiętymi miejscami, np. `DATA_A`, `projekty`, `Google Drive`, `NAS1\backup`, `stanowisko3\DATA_A`, `Pobrane` oraz przycisk `+ dodaj ten katalog`. Ulubione można dodawać, usuwać i zmieniać ich kolejność; klik przeskakuje w to miejsce w aktywnym panelu. Ulubionym może być katalog lokalny, katalog na maszynie SSH albo katalog Google Drive.
5. **Obszar główny:** widok 1 albo widok 2 (opis niżej).
6. **Pasek operacji na dole** (jak Total Commander): `Kopiuj F5`, `Przenieś F6`, `Zmień nazwę F2`, `Nowy katalog F7`, `Kasuj F8`, `Kolejka (n)`, plus podpowiedzi, np. „zaznacz kilka plików: Ctrl + klik”, „kasowanie najpierw do Kosza”.

## 3. Widok 1: Tarcza (foldery jak na stronie Programs)

- Po lewej duża tarcza/pierścień rysowana cienką linią, z kreskami podziału na obwodzie.
- Na pierścieniu jasnokremowe koła-huby folderów z literą lub inicjałami w środku (np. `P` projekty, `Z` zegar-OBD, `DA` DATA_A, `N` NAS1). Przy każdym hubie pozioma etykieta: nazwa folderu i pod nią mniejsza, przygaszona informacja (wielkość i liczba elementów).
- Na zewnątrz pierścienia klastry cienkich pasków o różnej wysokości, jak kod kreskowy zawinięty wokół koła; od klastrów prowadzą delikatne linie zbiegające się w pomarańczowej kropce na pierścieniu.
- Wnętrze tarczy wypełnia mozaika małych kolorowych kropek w koncentrycznych pierścieniach (pliki), a w środku ciemna „studnia” z liczbą plików i nazwą bieżącego katalogu, np. `128 plików / C:\DATA_A`.
- Po prawej pliki wybranego folderu w **małych kwadratowych okienkach z podglądem**: kwadratowa miniaturka, pod nią nazwa oraz rozmiar i rodzaj, np. `zrzut-agenta.png / 248 KB · obraz`. Wybrany plik ma pomarańczową obwódkę i kropkę.
- Pod siatką pasek wybranego pliku: większy kwadratowy podgląd, nazwa, pełna ścieżka, typ, rozmiar, wymiary (dla obrazu), data zmiany oraz przyciski `Otwórz` i `Pokaż folder`. Podgląd jest tylko do odczytu; plik otwiera się dopiero po kliknięciu `Otwórz` albo Enter.
- Na dole krótki opis i statystyki: liczba folderów, plików, obrazów i łączny rozmiar.

## 4. Widok 2: Pływające pliki (jak widok szczegółów HexBrain)

- Bieżący katalog jest w środku jako mały pomarańczowy pierścień z kropką i nazwą pod spodem. Nad nim nagłówek: mała etykieta `KATALOG`, nazwa katalogu i pomarańczowa informacja o liczbie elementów i łącznym rozmiarze.
- Pliki i podkatalogi **pływają wokół katalogu**, połączone z nim cienkimi kropkowanymi liniami. Każdy plik ma małą kwadratową miniaturkę z zawartością, a przy niej: nad nazwą rozmiar i datę (np. `248 KB · 25.12.2026`), nazwę pliku i jedną linijkę z treścią/opisem (np. pierwsze słowa tekstu, `1920 × 1080 · pulpit Agenta`, `0:42 · klatka z testu`).
- Dwa układy do ustawienia:
  - **Koło** (domyślny): pliki rozrzucone w kółku wokół katalogu, jak na zrzucie ze strony.
  - **Według filtra**: pliki ustawione w kolejności według wybranego sortowania (data, rozmiar, nazwa albo typ), np. w dwóch kolumnach po bokach środka. Przy sortowaniu po rozmiarze większe pliki mogą mieć większą miniaturkę.
- Pliki lekko pływają (delikatny ruch jak na stronie). Po najechaniu myszką plik zatrzymuje się, a jego podgląd rośnie, żeby dało się przeczytać treść. Ruch można wyłączyć w ustawieniach.
- Klik wybiera plik, Enter otwiera, dwuklik w katalog wchodzi do środka. Przy dużej liczbie plików program pokazuje najpierw najważniejsze/najnowsze i daje szukanie oraz filtrowanie, zamiast rysować setki węzłów naraz.

## 5. Miniaturki i informacje przy plikach

- Miniaturka ma pokazywać **prawdziwą zawartość**, nie ikonkę rodzaju pliku:
  - obraz: miniaturka tego konkretnego zdjęcia/obrazu,
  - tekst i kod: pierwsze linie pliku,
  - wideo: klatka z filmu i czas trwania,
  - PDF: pierwsza strona i liczba stron,
  - audio: kształt fali i czas trwania,
  - archiwum ZIP: informacja, ile plików jest w środku,
  - tabela CSV: nagłówek i liczba wierszy,
  - katalog: miniaturka folderu oraz **jego wielkość** (suma wszystkiego w środku) i liczba elementów, np. `zegar-OBD / 1,4 GB · 32 el.`, `geomini / 486 MB · 18 el.`
- Przy każdym pliku widać **rozmiar** i datę. W ustawieniach można osobno włączać i wyłączać pokazywanie przy pliku: rozmiaru, daty i treści.
- Wielkość katalogu program liczy w tle, bez blokowania okna: najpierw pokazuje `liczę…`, potem wynik. Wyniki i miniaturki trzyma w pamięci podręcznej obok `.exe`, żeby nie liczyć i nie generować od zera przy każdym otwarciu. Dla dużych plików do podglądu czyta tylko początek; dla plików zdalnych pobiera tylko kawałek potrzebny do miniaturki, nie cały plik.

## 6. Drugi panel (ukryty) i kopiowanie przeciągnięciem

- Program jest dwupanelowy, ale **drugi panel jest domyślnie ukryty**. U góry zawsze widać tylko jego skrót z katalogiem docelowym, np. `Panel 2: NAS1\backup`.
- **Klik w skrót panelu 2:** panel 1 zwija się animacją (chowa się), panel 2 rozwija się i wskakuje na jego miejsce. Kolejny klik wraca do panelu 1. Każdy panel pamięta swój katalog, widok, układ i sortowanie, także gdy użytkownik chodzi po innych katalogach w drugim panelu.
- **Złap i upuść:** przeciągnięcie pliku (lub zaznaczonej paczki) na skrót panelu 2 u góry kopiuje go do katalogu z drugiego panelu, bez otwierania tego panelu. Podczas przeciągania skrót się podświetla i pokazuje, dokąd kopiuje, np. `kopiuj do NAS1\backup`. `Shift + upuść` przenosi zamiast kopiować.
- Panel 2 może wskazywać katalog lokalny, katalog na maszynie przez SSH/Tailscale albo katalog Google Drive, więc kopiowanie między komputerami i chmurą działa tym samym przeciągnięciem.
- Jeśli plik o tej nazwie już istnieje w miejscu docelowym, program pyta przed nadpisaniem (nadpisz / pomiń / zmień nazwę / zastosuj do wszystkich).

## 7. Operacje jak w Total Commanderze i kolejka

- Zaznaczanie: klik wybiera jeden plik, `Ctrl + klik` dokłada kolejne, `Shift + klik` zaznacza zakres.
- Operacje: **kopiuj (F5), przenieś (F6), zmień nazwę (F2, w miejscu przy pliku), nowy katalog (F7), kasuj (F8)**. Kopiowanie i przenoszenie idzie do katalogu z drugiego panelu albo na skrót panelu 2.
- **Kolejkowanie:** każde kopiowanie, przenoszenie i kasowanie trafia do kolejki operacji i wykonuje się po kolei w tle; okno dalej działa i można dokładać kolejne zadania. Szuflada kolejki pokazuje dla każdego zadania: rodzaj operacji, co i dokąd, **pasek postępu i orientacyjny czas** (np. `68% · zostało ok. 12 s`), łączny czas kolejki, przyciski `Pauza` i `Usuń z kolejki`. Błąd jednego zadania nie zatrzymuje reszty kolejki; błąd pokazuje się przy tym zadaniu.
- Kasowanie najpierw do Kosza (lokalnie) albo do kosza usługi (Google Drive); trwałe kasowanie tylko po wyraźnym potwierdzeniu. Na maszynach SSH kasowanie wymaga potwierdzenia i jest zapisywane w dzienniku operacji.
- Program prowadzi prosty dziennik operacji (co, skąd, dokąd, kiedy, wynik) w folderze danych obok `.exe`.

## 8. Połączenia: Tailscale, SSH, Google Drive

- **Tailscale w środku programu** (biblioteka tsnet): program sam jest urządzeniem w sieci Tailscale użytkownika, bez usługi Windows, bez sterownika VPN i bez praw administratora. Tylko ten program widzi sieć Tailscale; reszta komputera nie dostaje VPN-a.
- Przy pierwszym uruchomieniu program pokazuje link i otwiera przeglądarkę, żeby użytkownik zatwierdził urządzenie w swojej sieci Tailscale (tak jak przy dołączaniu przez przeglądarkę na laptopie). Potem stan i klucze trzyma w folderze danych obok `.exe`. W konfiguracji Tailscale: nazwa urządzenia, status połączenia, ponowne logowanie, wylogowanie i usunięcie kluczy. Ostrzeżenie w programie: kto ma folder danych, ma dostęp do sieci — przycisk „wyloguj i usuń klucze” ma być łatwo dostępny.
- **SSH/SFTP:** podstawowe połączenia to `stanowisko3` (Windows, przez Tailscale) i `NAS1` (Debian, przez Tailscale). Pliki zdalne program czyta i zapisuje przez SFTP. Konfiguracja połączenia: nazwa, adres Tailscale, użytkownik, klucz SSH generowany przez program (klucz publiczny do wklejenia na maszynie) albo hasło pytane przy łączeniu i **niezapisywane**. Przycisk testu połączenia. SMB (`\\maszyna\...`) nie jest wymagane i nie działa samo z siebie w tym trybie.
- **Google Drive:** opcja podłączenia Dysku Google jako kolejnego „napędu” i ulubionego miejsca. Logowanie przez przeglądarkę (OAuth), token trzymany w folderze danych obok `.exe`, z przyciskiem odłączenia konta. Na Dysku Google działają te same widoki, miniaturki (Google udostępnia miniaturki), rozmiar i data przy pliku, wielkość katalogu, kopiowanie/przenoszenie/kasowanie/zmiana nazwy i kolejka operacji, także kopiowanie między Dyskiem Google a dyskiem lokalnym, NAS1 i stanowisko3. Uwaga wdrożeniowa: Google wymaga projektu OAuth; program ma mieć kreator konfiguracji z instrukcją krok po kroku, jak użytkownik zakłada własny projekt/klient OAuth i wkleja dane do programu, zamiast wpisywać cudze klucze na stałe.
- Napędy lokalne (`C:`, `D:`, `E:` itd.), połączenia SSH, Google Drive i ulubione miejsca są równorzędnymi źródłami: każde może być otwarte w panelu 1 albo panelu 2 i każde może być celem kopiowania.

## 9. Ustawienia

- Widok startowy, układ (koło / według filtra), sortowanie, pokazywanie przy pliku rozmiaru/daty/treści.
- Ruch pływających plików: włączony/wyłączony, siła ruchu.
- Połączenia: Tailscale (logowanie, nazwa urządzenia, wylogowanie), SSH (maszyny, użytkownicy, klucze, test), Google Drive (konto, odłączenie).
- Ulubione: dodawanie bieżącego katalogu, usuwanie, kolejność.
- Pamięć podręczna miniaturek i wielkości katalogów: rozmiar, czyszczenie.
- Bezpieczeństwo: potwierdzenia nadpisywania i kasowania, dziennik operacji.

## 10. Wydajność i zachowanie przy dużych katalogach

- Okno ma działać płynnie: miniaturki i wielkości katalogów liczą się w tle, wyniki pojawiają się stopniowo, z paskiem postępu tam, gdzie to ma sens.
- Duże katalogi: program nie rysuje setek węzłów naraz; pokazuje ograniczoną liczbę, daje szukanie po nazwie, filtrowanie po typie i sortowanie. Układ „według filtra” jest do pracy z dużą liczbą plików, układ „koło” do przeglądania.
- Operacje sieciowe (SSH, Google Drive) nie blokują okna; zerwanie połączenia pokazuje czytelny błąd i pozwala ponowić zadanie z kolejki.

## 11. Bezpieczeństwo i zasady

- Nic nie kasuje i nie nadpisuje bez potwierdzenia użytkownika, poza wyraźnie wybraną opcją „zastosuj do wszystkich” w jednym zadaniu.
- Hasła nie są zapisywane. Klucze SSH, stan Tailscale i token Google Drive leżą tylko w folderze danych obok `.exe`; program ostrzega, że ten folder trzeba chronić jak klucz.
- Program nie wysyła plików ani danych nigdzie poza wybrane przez użytkownika połączenia (Tailscale/SSH/Google Drive).
- Każda operacja na plikach jest zapisana w dzienniku operacji.

## 12. Etapy budowy i raportowanie postępu

Buduj etapami i po każdym etapie pokazuj użytkownikowi **pasek postępu, czas, który minął, i orientacyjny czas do końca** (szacunek, aktualizowany po etapach, nie obietnica co do minuty):

1. Projekt i mockupy — gotowe (ok. 10%).
2. Okno programu, widoki tarczy i pływających plików, pliki lokalne, prawdziwe miniaturki, wielkość katalogów — orientacyjnie 1–2 godz. Po tym etapie pierwszy działający prototyp lokalny do testu użytkownika.
3. Ukryty panel 2, animacja zwijania/rozwijania, przeciągnij i upuść, operacje i kolejka — orientacyjnie 45–90 min.
4. Tailscale w środku, SSH do stanowisko3 i NAS1, konfiguracja połączeń, Google Drive i ulubione — orientacyjnie 1–2 godz.
5. Test na Windows, poprawki, jeden plik portable do testu użytkownika — orientacyjnie 45–90 min.

Łącznie orientacyjnie 4–7 godzin pracy etapami. Nie ogłaszaj „działa / naprawione” przed testem użytkownika; mów „zainstalowane / gotowe do Twojego testu” i pokazuj dowód (zrzut ekranu, wynik testu).

## 13. Kryteria akceptacji (checklista testu)

- [ ] Program startuje z jednego `.exe` bez instalacji i bez praw administratora; dane trzyma obok `.exe`.
- [ ] Widok tarczy: foldery na pierścieniu jak na stronie Programs, pliki w kwadratowych okienkach z podglądem.
- [ ] Widok pływających plików: pliki w kole wokół katalogu, kropkowane linie, miniaturka zawartości, rozmiar i data przy pliku; układ „według filtra” sortuje po dacie/rozmiarze/nazwie/typie.
- [ ] Miniaturki są prawdziwe (zdjęcie, pierwsze linie tekstu/kodu, klatka wideo, pierwsza strona PDF), a katalog pokazuje swoją wielkość.
- [ ] Ścieżka u góry pokazuje drzewo, w którym jestem; klik segmentu przeskakuje; napędy C/D/E zmieniają dysk.
- [ ] Ulubione działają, w tym Google Drive; bieżący katalog da się dodać do ulubionych.
- [ ] Panel 2 jest ukryty, skrót u góry pokazuje katalog docelowy; klik zwija panel 1 animacją i rozwija panel 2; przeciągnięcie pliku na skrót kopiuje tam, Shift przenosi.
- [ ] Operacje F5/F6/F2/F7/F8 działają, zadania kolejkują się, kolejka pokazuje pasek postępu i orientacyjny czas, pauza i usuwanie z kolejki działają, kasowanie idzie najpierw do Kosza.
- [ ] Tailscale loguje się przez przeglądarkę przy pierwszym uruchomieniu; stanowisko3 i NAS1 otwierają się przez SSH; kopiowanie lokalne ↔ NAS1 działa przez kolejkę.
- [ ] Google Drive po zalogowaniu przez przeglądarkę pokazuje pliki z miniaturkami, rozmiarem i datą; kopiowanie na dysk lokalny i z powrotem działa przez kolejkę.
- [ ] Nadpisywanie i kasowanie pytają o zgodę; dziennik operacji zapisuje, co się stało.

## 14. Poza zakresem pierwszej wersji

- Edytor plików, podgląd edytowalny, synchronizacja w tle jak w kliencie Dysku Google, udostępnianie linków, obsługa innych chmur niż Google Drive, wersja na telefon. Te rzeczy można dołożyć później, po teście pierwszej wersji.

## 15. Materiały projektowe

Mockupy przygotowane przed budową (folder `przegladarka-plikow`): `projekt.png` (tarcza folderów + kwadratowe okienka), `projekt2.png` (rozwinięty katalog z podglądem treści przy plikach), `projekt3.png` (pływające pliki wokół katalogu), `projekt4.png` (pliki w kole, rozmiar i data przy pliku, ustawienia układu i sortowania), `projekt5.png` (ukryty panel 2 i skrót do kopiowania), `projekt6.png` (prawdziwe miniaturki i wielkość katalogów), `projekt7.png` (ścieżka, napędy, połączenia SSH/Tailscale), `projekt8.png` (operacje jak Total Commander i kolejka), `projekt9.png` (napędy C/D/E, ulubione i Google Drive).
