# Konstruktionsregeln für gedruckte Hörner

Stand 22.12.2026. Noch kein Horn gedruckt. Jede Regel steht in genau einer der drei Gruppen: **belegt** (mit Quelle),
**angenommen** (unsere Entscheidung, noch ohne Beweis) oder **gemessen** (am echten Druck). Nach jedem Druck wird die
Tabelle unten ergänzt. Bestätigt oder widerlegt eine Messung eine Annahme, wandert die Regel in die dritte Gruppe.

## 1. Belegt

| Regel | Wert | Quelle |
|---|---|---|
| Überhang ohne Stütze, gemessen zur Senkrechten | bis 45° sicher, je nach Drucker 45 bis 60° | [Prusa](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135), [Hubs](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/?action/), [Universität Zürich](https://www.amf.uzh.ch/dam/jcr:fd1ee024-1a98-488b-89ec-ffd85befa786/Design-Guideline-FDM.pdf) |
| Waagerechte Brücke ohne sichtbares Durchhängen | unter 5 mm | Hubs |
| Dünnste Wand | 1,0 mm | Universität Zürich |
| Wandstärke aus Bahnen, 0,4-mm-Düse | 0,45 mm je Bahn, 4 Bahnen 1,8 mm | Prusa |
| Spiel zwischen Teilen, die ineinandergreifen | 0,3 mm als Startwert (Prusa), 0,5 mm (Universität Zürich) | siehe links |
| Löcher mit genauem Maß | kleiner drucken und aufbohren, vorher Probedruck | Hubs |
| Kanten auf dem Druckbett | Fase; Hubs lässt auch eine Rundung zu | Prusa, Hubs |
| Festigkeit | zwischen den Schichten am schwächsten, Teil danach ausrichten | Prusa, Hubs |
| Teilen des Modells | spart Stützen und erlaubt bessere Lage | Prusa |
| Form gegen Material | Bei zwei Hornformen aus Keramik und PLA war der Unterschied der Formen viel größer als der der Materialien. Dort: 0,2 mm Schichten, 15 % Füllung, innen glatt geschliffen. Eine Bachelorarbeit, Wandstärke und Rauheit nicht einzeln geprüft. | [Degerth 2026, Lund](https://lup.lub.lu.se/student-papers/record/9238065/file/9238068.pdf) |

## 2. Angenommen

| Annahme | Wert im Bauteil | Warum | Wie wir es prüfen |
|---|---|---|---|
| Hals unten, Mund oben drucken | | Die Innenseite liegt dann oben und bekommt keine Stützen. Die Wand kippt am Mund bis fast 90°, anders herum wären dort Stützen auf der Hornfläche. | Innenseite ansehen, Stufen am Mund messen |
| Wand | 5 mm | steif genug, rund 11 Bahnen breit | Klopfen, später Messung mit und ohne Dämmung hinten |
| Frontplatte in einem Stück mit dem Horn | 8 mm | Der Mund läuft ohne Kante in die Front, wie in der Rechnung. Zwischen Mund und Kastenrand sind nur 19 mm Platz. | Ebenheit mit Lineal |
| Horn kurz hinter dem Hals teilen | 14 mm | Neuer Treiber heißt neues kleines Teil, nicht neues Horn. Die Schraubenköpfe liegen verdeckt im Anschluss. | Stufe an der Fuge fühlen und messen |
| Zentrierring | 3 mm breit, 2 mm hoch, 0,3 mm Spiel je Seite | hält die Fuge fluchtend | Passung beim ersten Druck |
| Durchgangsloch M6 / M5 / Holzschraube 4 mm | 6,6 / 5,5 / 4,5 mm | übliche Durchgangslöcher, Druck macht Löcher eher enger | mit Messschieber |
| Keine Fase an Halsöffnung und Fuge | Ausnahme von der belegten Regel | Eine Fase würde die Hornfläche ändern. Stattdessen Ausgleich der ersten Schicht ("elephant foot") im Druckprogramm, Reste wegschaben. | Halsdurchmesser messen, Soll 25,6 mm |
| Je Treiber ein eigener Anschluss | nur Löcher, die der Treiber abdeckt | sonst Schallweg vom Horn in den Kasten | Fuge und Löcher beim Sweep abhören |
| Kunststoff neben Schraubenköpfen | mindestens 2 mm | Bauchwert | Risse suchen |
| Anzugsmoment M5 und M6 | 1 bis 1,5 Nm | Überschlag: 5 Nm drücken mit etwa 69 MPa auf die Auflage, PETG hält üblicherweise etwa 50 MPa | Drehmomentschlüssel, Auflage nach dem Lösen ansehen |
| Schraubenauflage im Anschluss | 6 mm Kunststoff, Scheiben unter jedem Kopf | soll 2,1 kg Treiber tragen, ungeprüft; zusätzlich Stütze unter dem Treiber im Kasten | Schrauben nach einem Tag und einer Woche nachziehen |
| Sechs Rippen am Hals | 6 mm dick | leiten das Treibergewicht in die Hornwand | Durchbiegung mit montiertem Treiber |
| Material | PETG, für die Messung geht auch PLA | PETG ist zäher | Verzug und Kriechen notieren |
| Füllung | 25 % Horn, 40 % Anschluss | Bauchwert | Gewicht und Klopfen |

## 3. Am echten Druck gemessen

Noch nichts. Je Druck eine Zeile:

| Datum | Teil und Datei | Drucker, Düse, Schicht, Material | Zeit und Gewicht, geplant und echt | Maße Soll und Ist | Was schiefging | Regel geändert? |
|---|---|---|---|---|---|---|

Messen: Front 410 × 410 mm, Mund 371,5 × 370,5 mm, Hals 25,6 mm, Löcher, Ebenheit der Front, Stufe an der Fuge.

## Feste Regeln für unsere Bauteile

1. Die Hornfläche kommt unverändert aus `geometry.py`. Geprüft wird immer die geschriebene STL-Datei, nicht das Modell im
   Speicher. Grenze 0,02 mm, das ist weit unter dem, was ein Drucker kann.
2. Vor dem großen Druck immer erst das kleine Anschlussteil drucken und den echten Treiber anhalten.
3. Jede Datei einmal durch ein Druckprogramm schicken, bevor sie jemand druckt: geschlossen, ein Stück, keine Stützen im
   Horn.
4. Ein anderer Halsdurchmesser ist eine andere Form und braucht eine neue Rechnung. Nur Lochbild und Schrauben sind frei.
