import viz
import vizconnect

# Uruchomienie sceny (Desktop lub VR)
# Jeśli nie masz pliku vizconnect_config.py, zamień poniższą linię na: viz.go()
vizconnect.go('vizconnect_config.py')

# Ładowanie modelu sali tronowej
# Upewnij się, że plik sala_tronowa.glb (lub .fbx) znajduje się w tym samym katalogu
model = viz.add('sala_tronowa.glb')

# Ustawienia modelu
model.setScale([1, 1, 1])
model.setPosition([0, 0, 0])
model.setEuler([0, 0, 0])

# Proste sterowanie chodzeniem (WASD + mysz w trybie desktop)
import vizcam
vizcam.WalkNavigate()

# Oświetlenie
viz.MainView.getHeadLight().disable()

light = viz.addLight()
light.setPosition([0, 6, 0])
light.intensity(2.5)

# Dodatkowe światło od strony tronu
light2 = viz.addLight()
light2.setPosition([0, -5, 4])
light2.intensity(1.2)
light2.color([1.0, 0.9, 0.75])

print("Sala tronowa załadowana.")
print("Naciśnij F5 w Vizardzie i wybierz tryb Desktop lub VR.")
