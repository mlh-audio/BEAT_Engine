# Was wir aus dem Regalbox-Video lernen

Stand 22.12.2026. Quelle: "Making an exceptional bookshelf speaker: Insane Clarity", Print Your Speakers,
<https://www.youtube.com/watch?v=rAfuclJrxJE>. Grundlage sind die automatischen Untertitel, Diagramme im Bild wurden nicht
ausgewertet. Die Untertitel verfälschen Namen; AKABAK, VituixCAD, ATH und SB Acoustics sind daraus erschlossen.
Der Kanal verkauft Bausätze dieser Box. Seine Messwerte sind nicht unabhängig geprüft.

## Laut Video

| Zeit | Aussage |
|---|---|
| 0:14 | Kasten, Horn, Treiber und Weiche beeinflussen sich. Deshalb als ein System entwerfen. |
| 1:40 | Treiber zuerst gewählt (SB-Acoustics-Tieftöner, SB19). Ein Vergleich mehrerer Kandidaten wird nicht gezeigt. |
| 2:17 bis 2:58 | AKABAK: Abstrahlbreite des Tieftöners bei der Trennung bestimmen (etwa 65° knapp über 1 kHz), dann das Horn (ATH) auf dieselbe Breite bringen. |
| 7:29 bis 7:49 | Treiber nicht nach Blick auf die Datenblattzahlen wählen, sondern die Zahlen in VituixCAD eingeben und rechnen. |
| 8:34 bis 9:32 | Gemessene Kennwerte wichen stark vom Hersteller ab, auch nach Einspielen und bei einer zweiten Charge. Der Bassreflexkasten musste neu entworfen werden. |
| 9:36 | Mit gemessenen Kennwerten lag die Simulation auf Achse höchstens 1,5 dB neben der Messung. |
| 10:46 bis 12:13 | Auslöschung bei 14 kHz im Hornhals, von der Simulation nicht gezeigt. 43 gedruckte Hörner bis zur Lösung: Schraubenlöcher gefüllt, Hornanfang verlegt, Profil angepasst. |
| 13:45 | Endstand: ±1,5 dB, 65° ± 5° von 1 bis 20 kHz. |
| 21:35 | Fazit: Simulation für den Grundentwurf, Messung und Prototypen für den Feinschliff. |

## Unsere Ableitung

1. Treiber in zwei Stufen wählen: Datenbank filtert, danach rechnet eine Simulation wenige Kandidaten. Verglichen werden
   Bass im Kasten, größter Pegel (Hub) und Abstrahlbreite bei der Trennfrequenz gegen das Horn.
2. Gekauften Treiber vor dem Kastenbau messen. Für Kompressionstreiber zählen Halsdurchmesser und Austrittswinkel.
3. Eine Rechnung bis 16 kHz beweist den Hornhals nicht. Unser Modell nutzt eine flache Scheibe statt des echten
   Treibers. Der getrennte Anschluss erlaubt, Varianten der ersten 14 mm einzeln zu drucken und zu messen.
4. Schraubenlöcher und Kanten nahe am Hals vermeiden oder füllen.
5. Unterschiede von hundertstel dB zwischen Formen sind am gebauten Horn nicht nachweisbar, wenn Rechnung und Messung
   um bis zu 1,5 dB auseinanderliegen.

Einschränkung: Im Video ist es eine Hochtonkalotte in einem flachen Horn, bei uns ein Kompressionstreiber. Der Einbruch
bei 14 kHz ist daher eine Warnung, keine Vorhersage.

## Programme

| Programm | Aufgabe im Video | Lizenz |
|---|---|---|
| VituixCAD | schnelle Treiberprüfung, Weiche | privat kostenlos, gewerblich kostenpflichtig ([Quelle](https://www.epanorama.net/blog/2024/11/15/vituixcad/)) |
| AKABAK | Abstrahlung, Kasten, Gesamtsystem | Hobbylizenz kostenlos auf Anfrage; Produktentwicklung braucht gekaufte Lizenz, Preis nicht genannt ([Quelle](http://randteam.de/Commercial/Licenses.html)) |
| ATH | Hornform erzeugen | nicht geprüft |
| DATS V3 (Messgerät) | Treiberkennwerte messen | Preis nicht geprüft |
