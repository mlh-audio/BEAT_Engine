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
| 10 | 22.12.2026 | Taugt die erste Fassung des lernenden Formenfinders? | je 60 Formen, Startwert 1 mit zwei Fassungen, Netz 3-mal gröber, 13 Frequenzen, CPU | blieb bei 81,4 und 80,8 Punkten hängen, obwohl das Modell selbst kaum noch Gewinn erwartete | Zwei Regeln ergänzt: umschauen, wenn unter 0,1 Punkte Gewinn zu erwarten sind; ein Gewinn muss auch die geglättete Vorhersage an bekannten Stellen schlagen, sonst jagt die Suche dem Netzrauschen hinterher |
| 11 | 22.12.2026 | Braucht der lernende Formenfinder weniger Formen als die Evolution? | Evolution 3 x 240 Formen, Formenfinder 4 x 60, Startwerte 1 bis 3 (und 4), gleiche Startformen, Netz und Frequenzen wie 10 | Formenfinder 83,0 / 82,5 / 82,8 / 83,0, Evolution 81,1 / 79,6 / 82,2, nach 60 Formen erst 78,9 / 77,0 / 80,9. Endnote der Evolution nach 23, 13 und 16 Formen erreicht; sie selbst war nach 118, 172 und 150 Formen auf 0,5 Punkte daran | In diesem Aufbau ja, in allen 3 Paaren. Versuch 13 zeigt, dass die genauen Zahlen nicht allgemein gelten. Die Regeln aus 10 entstanden an den Startwerten 1 und 2; 3 und 4 waren neu. Auf dem Mac noch zu bestätigen |
| 12 | 22.12.2026 | Halten die Sieger auf feinerem Netz? | je ein Sieger aus 4 Läufen von 11, Netz 1,5-mal feiner | Formenfinder 82,9 und 81,2, Evolution 81,0 und 81,1 | Das grobe Netz irrt sich um bis zu 1,2 Punkte. Der Vorteil bei der Endnote ist damit nicht belegt, der bei der Zahl der Formen schon eher |
| 13 | 22.12.2026 | Gilt das auch für neue Startwerte? (unabhängiges Review) | Startwerte 5 bis 7, Netz 4,5-mal gröber, 5 Frequenzen, sonst wie 11 | nach je 60 Formen Formenfinder 84,6 / 80,7 / 82,3, Evolution 78,5 / 78,8 / 79,1; Evolution nach 240: 80,8 / 81,7 / 82,1. Endnote der Evolution nach 16 Formen, gar nicht und nach 39 erreicht | Bei gleich vielen Formen vorn. Die Endnote einer viermal längeren Evolution erreicht er meist, aber nicht immer |
| 14 | 22.12.2026 | Warum ist das Modell zu sicher? | die 192 Vorhersagen aus 11 nachgerechnet, Suche unverändert | mit dem gelernten Netzrauschen liegen 98 statt 88 % der Ergebnisse in ± 2 Standardabweichungen | Das Rauschen fehlte in der Angabe. Es gehört in die Streuung, nicht in den Mittelwert: Dort drückt es die Vorhersage um etwa 1 Punkt zu tief. An neuen Läufen noch zu prüfen |

## Offen

- Findet ein anderer Startwert denselben Sieger?
- Hilft es wirklich, beide Winkel gleich zu setzen? (Versuch 9 war nur ein Rechenersatz)
- Braucht der lernende Formenfinder auch auf dem Mac, mit feinem Netz und 25 Frequenzen, weniger Formen als die Evolution?
