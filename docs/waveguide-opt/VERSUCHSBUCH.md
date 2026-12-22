# Versuchsbuch Formenfindung

Jeder Lauf mit Frage, Ergebnis und Lehre, auch misslungene. Neueste zuletzt. Was gespeichert wird:
[DOKUMENTATION.md](DOKUMENTATION.md). Noten verschiedener Versuche sind nur bei gleicher Note, gleichem Netz und gleichen
Frequenzen vergleichbar.

| Nr. | Datum | Frage | Aufbau | Ergebnis | Lehre |
|---|---|---|---|---|---|
| 1 | 22.12.2026 | Rechnet der neue Weg richtig? | Solana-Viertelnetz, CPU gegen Metal-Ergebnis aus Boundary Lab, 1018 und 4219 Hz | höchstens 0,0015 dB Unterschied bis -40 dB | Schnittstelle stimmt |
| 2 | 22.12.2026 | Läuft der Kreislauf? | Evolution und Zufall, je 96 Formen, 1 Startwert, Netz 3-mal gröber, 4 Frequenzen, CPU | 89,0 gegen 85,3 Punkte (neue Note) | Ablauf funktioniert. Kein Beleg, dass Evolution besser ist |
| 3 | 22.12.2026 | Wie genau ist das grobe Netz? | Sieger aus 2, Netz 1,5-mal feiner | Note 0,24 Punkte anders, Pegel bis 0,71 dB (bis -6 dB) | Netz 3-mal gröber taugt nur für Ablauftests |
| 4 | 22.12.2026 | Was taugt die Note für Nebenkeulen? | Druckwerte aus 2 neu benotet | keine Form hatte welche, 20 Punkte waren geschenkt | Nebenkeulen ziehen jetzt nur noch ab |
| 5 | 22.12.2026 | Trennt die Note gut von schlecht? | Solana und vier absichtlich schlechte Formen, 9 Frequenzen, CPU | Solana 71,4, schlechte Formen 33,8 bis 47,2 | Regel für den Vorabtest auf dem Mac vorher festgelegt: mindestens 10 Punkte Abstand |
| 6 | 22.12.2026 | Reicht der Bereich der Aufweitung? | Sieger aus 2 und Gegentest der Recherche | beste Werte an der Grenze 1,2 | Bereich auf 2,0 erweitert, vor dem ersten langen Lauf |
| 7 | 22.12.2026 | Übersteht ein Lauf Anhalten und Abbruch? | Evolution, 120 Formen, Aufweitung bis 2,0, Netz 3-mal gröber, 4 Frequenzen, CPU; nach 41 Formen angehalten, nach 45 beendet und neu gestartet | lief zu Ende, keine Form doppelt gerechnet; 85,4 Punkte, Sieger mit Aufweitung 0,9 | Der weitere Bereich hat das Ergebnis in diesem kurzen Lauf nicht verbessert (Versuch 2: 89,0 mit 96 Formen). Ein Startwert, daher keine Aussage |
| 8 | 22.12.2026 | Findet die Evolution von allein gute Formen? | `ga_1`: 600 Formen, Startwert 1, 25 Frequenzen, volles Netz, Metal, Commit 6399895. Nach 286 Formen beendet, weil die Claude-Sitzung auf dem Mac pausierte, nach 31 Minuten fortgesetzt, nichts verloren | 82,4 Punkte (feineres Netz 82,3), beste Zufallsform am Anfang 74,6. 2,2 h Rechenzeit | Nach 82 Formen schon 79,2, danach Vielfalt verloren und nur Feinschliff. 51 Formen fast gleich gut. Beide Winkel wurden von allein gleich. [Auswertung](laeufe/ga_1/auswertung.md) |
| 9 | 22.12.2026 | Welche einzelne Änderung an der Evolution zuerst testen? | Rechenersatz aus den 600 Formen von 8, 100 Startwerte je Änderung, Cloud | beide Winkel gleich: nach 120 Formen 80,5 statt 79,0 | Vorschlag für den nächsten Test, noch nicht mit echter Rechnung belegt. Mindestabstand zwischen Formen ist der zweite Kandidat |

## Offen

- Findet ein anderer Startwert denselben Sieger?
- Hilft es wirklich, beide Winkel gleich zu setzen? (Versuch 9 war nur ein Rechenersatz)
- Braucht eine Suche mit Ersatzmodell weniger Formen als die Evolution? Die Recherche prüft das gerade.
