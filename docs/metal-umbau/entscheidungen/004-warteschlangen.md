# 004: Abbruch nach 415 Hörnern in einem Prozess

22.12.2026, Untersuchung in der Cloud. Noch nichts umgebaut, Entscheidung offen.

## Frage

Die Sammlung (`7f421ec`) brach nach 415 Hörnern im selben Prozess mit einem `UndefRefError` in `MTLCommandQueue` ab. Der
Finder startete die Engine neu und rechnete die Form nach. Woran liegt es, und was ist die kleinste Abhilfe?

## Ursache

1. Der Fehler heißt: macOS hat keine neue Warteschlange mehr hergegeben. ObjectiveC.jl wirft ihn genau dann, wenn
   `newCommandQueue` leer zurückkommt.
2. Metal.jl legt je Julia-Task eine Warteschlange an (`global_queue`). `start_sweep_assembly_pipeline` startet je Horn
   eine neue Task, also kommt je Horn eine dazu.
3. Metal.jl 1.11.1 merkt sich je Warteschlange den letzten Auftrag in `MTL.last_committed_per_queue` und löscht den Eintrag
   nie. Die Engine räumt nach jedem Horn mit `GC.gc(true)` auf, das hilft hier aber nicht.

| Aussage | Stand |
|---|---|
| Je Horn eine neue Warteschlange, Einträge bleiben liegen | im Code gelesen |
| Speicheraufräumen gibt die gemerkten Aufträge nicht frei | nachgestellt unter Linux mit Platzhaltern: nach 415 Tasks und `GC.gc(true)` 415 von 415 noch da, nach Leeren der Tabelle 0 |
| Ein Auftrag hält seine Warteschlange am Leben | angenommen, Verhalten von macOS, nicht geprüft |
| macOS hat eine Obergrenze, hier um 415 | aus dem Abbruch geschlossen, keine Angabe von Apple gefunden |

Die Vermutung „nicht rechtzeitig frei“ stimmt damit in der Richtung. Nach dem Code werden sie aber gar nicht frei.

## Seit wann

Schon in 0.10.0. `BeatEngineCore.jl` mit der Task je Horn ist dateigleich, Metal.jl ist dort ebenfalls auf 1.11.1
festgelegt. Der Metal-Shader nimmt die vorhandene Warteschlange und legt keine an. Metal.jl löscht die Einträge auch in
1.13.0 und im aktuellen Stand nicht.

Früher fiel es nicht auf, weil kein Prozess so lange lief: `ga_1` hatte 600 Formen, die Engine startete aber nach 286
neu, danach liefen 314 am Stück.

## Optionen

| | Abhilfe | Bewertung |
|---|---|---|
| A | Nichts ändern | Der Finder startet die Engine nach einem Fehler schon selbst neu. Kosten im Lauf: rund 20 s, kein Verlust |
| B | Finder startet die Engine nach 300 Formen vorsorglich neu | Kostet ebenfalls einen Neustart, spart also nichts. Hilft Boundary Lab nicht |
| C | Engine: eine dauerhafte Task für alle Hörner statt einer neuen je Horn | Behebt es für unseren Fall, ohne Interna von Metal.jl. Rechnung und Reihenfolge bleiben gleich |
| D | Engine: Eintrag in Metal.jl nach jedem Horn löschen | Kleiner, greift aber in Interna ein und hängt an der ungeprüften Annahme oben |
| E | Fehler an Metal.jl melden | Richtige Stelle, hilft erst mit einer neuen Version. Nur mit Marvins Freigabe |

## Vorschlag

- Bis Schritt 4 des Trainingsplans fertig ist: A. Engine und Finder bleiben unverändert, auch `compare` startet nach einem
  Fehler neu.
- Danach auf dem Mac `docs/metal-umbau/warteschlangen-probe.jl` laufen lassen. Erwartet: `neu` bricht ab, `geleert` und
  `dauerhaft` nicht. Bricht `neu` nicht ab, ist die Ursache nicht vollständig verstanden.
- Bestätigt sich das, C als eigener PR, nach Marvins Ja, mit Prüfung gegen 0.10.0 und einem Lauf über mehr als 450
  Hörner in einem Prozess.
