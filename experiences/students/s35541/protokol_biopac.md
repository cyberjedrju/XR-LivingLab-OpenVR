[Wersja angielska](../en/biopac_protocol.md)

# Konkurs VR Wellbeing Challenge

Demonstracja dydaktyczna, a nie dowód skuteczności klinicznej.

Udział jest dobrowolny. Zarejestruj pięciominutowy pomiar bazowy i pięciominutowe doświadczenie VR w porównywalnych warunkach siedzących. Rejestruj SCL (EDA), RMSSD wyznaczone z EKG oraz oddech, jeśli jest dostępny. Kontroluj artefakty i równoważ kolejność, jeśli to możliwe; wcześniej ustal wykluczenia i punktację. Zmiany HRV lub EDA nie dowodzą poprawy dobrostanu. Nie publikuj danych identyfikujących w GitHub.

## Połączenie BIOPAC

Wybierz jeden tryb w [template/main.py](../../template/main.py).

```python
MARKER_MODE = 'OFF'  # OFF, TTL lub NDT
TTL_PORT = None     # sprawdzony adres portu LPT
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05
```

- OFF: tylko konsola, bez sprzętu.
- TTL: ośmiobitowe impulsy cyfrowe przez fizyczny port LPT.
- NDT: zdarzenia programowe przesyłane przez sieć do AcqKnowledge.

### TTL

Użyj sprawdzonego fizycznego portu równoległego, zgodnego modułu i sterownika `vizparallel`, właściwego izolowanego interfejsu cyfrowego BIOPAC oraz przewodu. Ustaw rzeczywisty adres wejścia-wyjścia komputera, nie kopiuj adresu innego stanowiska. Zwykłe adaptery drukarkowe USB nie są obsługiwane. Zgodność starszego modułu z Vizard 8.3.1 w wersji 64-bitowej wymaga sprawdzenia. Szeregowe urządzenia USB-TTL wymagają osobnego adaptera programowego, którego tu nie ma.

Z prowadzącym ustaw odpowiednie linie cyfrowe jako wejścia i włącz ich rejestrację w AcqKnowledge. Sprawdź mapowanie bitów i zgodność napięć. Nigdy nie podłączaj tych wyjść bezpośrednio do elektrod uczestnika. Rozpocznij rejestrację ręcznie.

Kody 1–255 trafiają do portu; stan spoczynkowy to zero. Domyślna szerokość impulsu wynosi 200 ms, a przerwa w stanie zerowym 50 ms. Szybko następujące po sobie zgłoszenia trafiają do kolejki i są opóźniane. Czasy zależą od harmonogramu klatek; sprawdź rzeczywiste czasy i odbiór.

[Nota aplikacyjna BIOPAC nr 239](https://www.biopac.com/application-note/vizard-to-acqknowledge-via-parallel-port/).

### NDT

Włącz NDT i automatyczne wykrywanie w ustawieniach sieciowych AcqKnowledge. Uruchom program ponownie i upewnij się, że wykrywany jest tylko właściwy serwer. Rozpocznij rejestrację ręcznie i włącz Events w menu Image.

Kod wykorzystuje `biopacndt.AcqNdtQuickConnect()` oraz `insertGlobalEvent()`. Opóźnienie sieciowe nie jest gwarantowane. [Dokumentacja WorldViz](https://docs.worldviz.com/vizard/latest/Biopac_physiological_recording.htm).

## Wspólne markery

| Kod | Zdarzenie |
|---|---|
| 1 | START – początek |
| 2 | END – koniec |
| 3 | TEST – test |
| 4 | ABORT – przerwanie |
| 5 | RESET – reset |

W obu trybach używaj `marker(code, name)`. SPACE lub prawy spust wysyła marker testowy; ENTER lub A rozpoczyna sesję; E lub B kończy; R przerywa i resetuje; ESC ma zakończyć kolejkę impulsów TTL przed zamknięciem programu. Wymuszone zamknięcie może skrócić impuls. Błędy są jawne; program nie przełącza się automatycznie na inną metodę. Wpis w konsoli lub wywołanie sterownika nie dowodzi odbioru. Przed badaniem sprawdź wszystkie kody i czasy w rzeczywistym zapisie.

Stopka BIOPAC znajduje się w szablonie. Przykłady nie wysyłają tych markerów. Skopiuj lub dostosuj stopkę i sprawdź momenty zdarzeń w swoim doświadczeniu.
