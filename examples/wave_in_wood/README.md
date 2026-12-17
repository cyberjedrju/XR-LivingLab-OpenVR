# Fala w drewnie i Tancerka / Wave in Wood and Dancer

Dwie rzeźby kinetyczne w galerii WorldViz. Po lewej **Fala w drewnie**: ruch przechodzi od barków przez łokcie aż do dłoni. Po prawej **Tancerka**: biodra przenoszą ciężar z nogi na nogę, barki odpowiadają przeciwnym skrętem, kolana lekko pracują, a stopy pozostają na podstawie. Tancerka ma formę drewnianego manekina do rysowania: gładką głowę, osobne człony i widoczne kuliste stawy, bez włosów i stroju. Oba mechanizmy napędowe są widoczne. Figury są proceduralne; rysunek drewna jest celowo delikatny.

## Uruchomienie

Windows + WorldViz Vizard 8. Otwórz `main.py` i naciśnij **F5**. Wersja na monitor.

| Klawisz | Działanie |
| --- | --- |
| Spacja | Zatrzymaj lub wznów obie rzeźby |
| Lewo / prawo | Obejdź rzeźby w dostępnym zakresie |
| Góra / dół | Zbliż lub oddal plan ogólny |
| F | Detal twarzy pierwszej rzeźby / powrót |
| G | Detal tancerki i pracy bioder / powrót |
| 1 / 2 / 3 | Tempo 0,5× / 1× / 1,5× |
| Home / R | Wróć do planu ogólnego / zresetuj również ruch |
| Esc | Wyjdź |

## Galeria

Skrypt nie dodaje ścian, podłogi ani drugiej sali. Wczytuje `gallery.osgb` ze ścieżek względem `main.py` (m.in. `assets/gallery.osgb` lub katalogi `VizardEnvironments`), a następnie z biblioteki i instalacji Vizard. Nie dołączamy modelu WorldViz do repo. Jeśli model nie jest dostępny, pojawią się same rzeźby na neutralnym tle.

Po wczytaniu modelu skrypt wyznacza punkt odniesienia w okolicy środka galerii i przesuwa obie figury dokładnie o 4 m w głąb, po osi ekspozycji. Punkt startowy kamery nie przesuwa się razem z nimi. Gdy model zasłania widok po przesunięciu, w konsoli pojawi się informacja; skrypt nie zmienia zadanego odsunięcia. Obrót i zoom podlegają kontroli linii widzenia. Jeśli sprawdzenie modelu nie zwróci wolnego pola, skrypt informuje o tym w konsoli i używa domyślnego punktu demonstracyjnego.

**Testy:** sprawdzono składnię, siatki, ruch, sterowanie, ścieżki ładowania, przesunięcie o 4 m przy niezmienionej pozycji startowej kamery i wybór widoku z zasłoniętą stroną w symulacji API Vizard. Właściwy render i ustawienie w modelu WorldViz wymagają sprawdzenia na Windows.

**Inspiracja:** *Tireless Dancer* (2023), Jakob Grosse-Ophoff, [portfolio](https://www.jakobgrosseophoff.com/kinetic-sculptures/), [opis i fotografie, s. 3](https://www.jakobgrosseophoff.com/wp-content/uploads/2025/05/Catalog-for-auction-by-Jakob-Grosse-Ophoff.pdf#page=3). Tancerka jest osobną autorską figurą; nie użyto modeli ani zdjęć artysty. Kod przykładu: GPL-3.0-only.

## English summary

Two procedural kinetic sculptures in the original WorldViz gallery. The figure on the left carries a wave through the arms; the dancer on the right shifts her hips as her shoulders counter-rotate and her feet remain planted. She is sculpted as a plain artist's wooden mannequin. Both figures stand four metres farther from the original viewer. Open `main.py` and press **F5**. **F/G** select detail views; **Home** returns to the wide view.
