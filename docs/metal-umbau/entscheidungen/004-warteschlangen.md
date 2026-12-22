# 004: Abbruch nach 415 Hörnern in einem Prozess

22.12.2026, Untersuchung in der Cloud, Probe auf dem M1 Max, PR 19. Ursache bestätigt. Noch nichts umgebaut,
Entscheidung offen. Die Probe rechnet nur mit kleinen Feldern, in der echten Engine ist noch keine Abhilfe erprobt.

## Frage

Die Sammlung (`7f421ec`) brach nach 415 Hörnern im selben Prozess mit einem `UndefRefError` in `MTLCommandQueue` ab. Der
Finder startete die Engine neu und rechnete die Form nach (375 Formen der Sammlung und 40 Prüfhörner, laut
`sammlung_1.log` und `evaluations.jsonl`). Woran liegt es, und was ist die kleinste Abhilfe?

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
| Ein Auftrag hält seine Warteschlange am Leben | auf dem Mac bestätigt: ohne die gemerkten Einträge kein Abbruch |
| macOS hat eine Obergrenze | auf dem Mac gemessen: nach 416 Einträgen ist Schluss, keine Angabe von Apple gefunden |

Die Vermutung „nicht rechtzeitig frei“ stimmt damit in der Richtung. Nach dem Code werden sie aber gar nicht frei.

## Probe auf dem Mac

M1 Max, `ee8bce6`, `warteschlangen-probe.jl`, je Variante ein Lauf in einem eigenen Prozess, höchstens 1500 Runden.

| Variante | Ergebnis | Einträge am Ende |
|---|---|---:|
| `neu`: je Runde eine neue Task, wie die Engine | Abbruch in Runde 417, gleicher `UndefRefError` in `MTLCommandQueue` | 416 |
| `geleert`: ebenso, Eintrag danach gelöscht | 1500 Runden ohne Fehler | 0 |
| `dauerhaft`: eine Task für alle Runden | 1500 Runden ohne Fehler | 1 |

Die Grenze passt zum Abbruch in der Sammlung: 415 Hörner und die Haupt-Task, die Netzdaten und Feld rechnet, ergeben 416
Warteschlangen.

Bei `neu` meldete macOS vor dem Abbruch siebenmal „Context leak detected“, bei den anderen nicht. Die Probe rechnet nur
mit kleinen Feldern. Dass eine Abhilfe in der echten Engine über mehr als 416 Hörner hält, ist noch nicht gezeigt.

## Seit wann

Schon in 0.10.0. `BeatEngineCore.jl` mit der Task je Horn ist dateigleich, Metal.jl ist dort ebenfalls auf 1.11.1
festgelegt. Der Metal-Shader nimmt die vorhandene Warteschlange und legt keine an. Metal.jl löscht die Einträge auch in
1.13.0 und im aktuellen Stand nicht.

Früher fiel es nicht auf, weil kein Prozess so lange lief: `ga_1` hatte 600 Formen, die Engine startete aber nach 286
neu, danach liefen 314 am Stück.

## Optionen

| | Abhilfe | Bewertung |
|---|---|---|
| A | Nichts ändern | Der Finder startet die Engine nach einem Fehler schon selbst neu. Kosten: rund 20 s (28 s zwischen zwei fertigen Formen statt sonst 9 s), kein Verlust |
| B | Finder startet die Engine nach 300 Formen vorsorglich neu | Kostet ebenfalls einen Neustart, spart also nichts. Hilft Boundary Lab nicht |
| C | Engine: eine dauerhafte Task für alle Hörner statt einer neuen je Horn | In der Probe wirksam, ohne Interna von Metal.jl. Rechnung und Reihenfolge sollten gleich bleiben, das ist noch zu prüfen. Muss alle drei Aufrufe abdecken: `BeatEngineCompiledDriver.jl` (zwei, Außenraum und gekoppelt) und `BeatEngineDriver.jl` |
| D | Engine: Eintrag in Metal.jl nach jedem Horn löschen | Kleiner und in der Probe wirksam, greift aber in Interna von Metal.jl ein |
| E | Fehler an Metal.jl melden | Richtige Stelle, hilft erst mit einer neuen Version. Nur mit Marvins Freigabe |

## Vorschlag

- Bis Schritt 4 des Trainingsplans fertig ist: A. Engine und Finder bleiben unverändert, auch `compare` startet nach einem
  Fehler neu.
- Danach C als eigener PR, nach Marvins Ja, mit Prüfung gegen 0.10.0 und einem Lauf über mehr als 450 Hörner in einem
  Prozess.
