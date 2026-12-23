# Vorversuch in der Cloud: Regeln

23.12.2026, festgelegt vor der ersten Suche. Nur Vorbereitung für Phase C, keine Entscheidung über Wandformen.

Zwei Felder: Verhältnis 15 bei 90 Grad und Verhältnis 9 bei 60 Grad. Fernfeld, 24 Frequenzen von 1,12 bis 16 kHz, grobes
Netz (10 Elemente je Wellenlänge), 120 gerechnete Hörner je Suche, 3 Startwerte. Hörner, die nur Steigungen messen, zählen mit.

## 1. Wie suchen? (Marvins Frage nach einem Gradientenverfahren)

Freie Kurve mit 8 Punkten, gleiche Zahl von Rechnungen:

| Weg | Ablauf |
|---|---|
| Finder | 12 zufällige Formen, dann lernende Suche |
| Gradient | dieselben 12 Formen, dann Gradient von der besten, der nächstbesten usw. |
| beides | Finder bis Form 50, dann Gradient von der besten, der nächstbesten usw. |

Ein Weg ersetzt den Finder in Phase C, wenn seine Sieger auf doppelt so feinem Netz in mindestens 5 von 6 Paaren (2 Felder mal
3 Startwerte) besser sind als die des Finders und der Median des Vorsprungs mindestens 0,5 Punkte beträgt. Erfüllen es
beide, gilt der mit dem größeren Median. Erfüllt es keiner, bleibt der Finder. Der gewählte Weg gilt dann für alle drei Wände.

## 2. Was bringen die Wände ungefähr, und was wird aus dem Buckel?

Heutige Formel und R-OSSE mit dem gewählten Weg in denselben Feldern. Angezeigt werden Winkelfehler von 1,1 bis 8 kHz und der
größte Winkel zwischen 3,5 und 5,7 kHz, beides auf doppelt so feinem Netz. Das ist nur ein Hinweis ohne Regel.
