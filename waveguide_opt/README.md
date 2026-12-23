# Waveguide-Optimierung, Testfall 0

Baut die Solana-Methode nach: 5 Maße, genetischer Algorithmus mit SBX-Kreuzung, eine Note bis 100, Ziel 90 × 90 Grad.
Die Engine bleibt unverändert. Konzept: https://claude.ai/artifact/VBU5uPeCZaW9eb3mcTHC5T

| Datei | Aufgabe |
|---|---|
| `geometry.py` | Form aus 5 Maßen, Baubarkeit, Viertelnetz (ohne Gmsh, etwa 0,1 s): fein im Horn, hinten am Gehäuse gröber |
| `engine.py` | ein warmer BEAT-Worker, Netz im Speicher, Druck in 7 Ebenen (0 bis 90 Grad in 15er-Schritten). Die Note liest nur waagerecht, senkrecht und diagonal |
| `scoring.py` | Abdeckung 50, Welligkeit 31, Schulter 19 Punkte; Nebenkeulen bis 90° ziehen bis zu 20 ab |
| `evenness.py` | zweite Note in dB, ohne Gewichte: Unruhe und Drift. Steht daneben, die Suche benutzt sie nicht |
| `steckbrief.py` | feste Zahlen neben der Note, zum Beispiel die Note ab 1 kHz. Nur Anzeige |
| `pretest.py` | Vorabtest vor dem ersten langen Lauf |
| `journal.py`, `bericht.py` | wer, wann, womit; Versuchsbuch und Bericht mit Bildern |
| `druckteil.py` | Druckdateien mit Wand, Front und Treiberanschluss, siehe `docs/waveguide-opt/druck/` |
| `search.py` | Evolution, Zufallsvergleich, Protokoll, Wiederaufnahme |
| `surrogate.py` | lernender Formenfinder: sagt die Abstrahlkurven voraus und rechnet nur die aussichtsreichste Form |

## Bis 16 kHz (seit 22.12.2026)

31 Frequenzen von 0,5 bis 16 kHz und ein abgestuftes Netz mit rund 5.800 statt 7.900 Dreiecken, gemessen 10,7 s je Form auf dem
M1 Max. Netzfehler und Zeiten: [NETZ-16KHZ.md](../docs/waveguide-opt/NETZ-16KHZ.md).

- **Alte und neue Noten sind nicht vergleichbar.** Das Siegerhorn aus `ga_1` hat bis 8 kHz 82,4 und bis 16 kHz 79,4 Punkte.
  `compare` lehnt gemischte Läufe ab.
- Ältere Laufordner lassen sich weiter lesen und neu benoten, aber nicht fortsetzen. Für `check` und `netzrauschen` braucht es
  den Codestand, mit dem sie gerechnet sind.
- Der Vorabtest benotet weiter bis 8 kHz, weil das Solana-Netz darüber zu grob ist. Die Zeit rechnet er auf 31 Frequenzen hoch.

Ausgangspunkt für den [Trainingsplan](../docs/waveguide-opt/TRAININGSPLAN.md), Schritt 1, mit einem Befehl aus einer festen
Kopie des geprüften Commits: [start16.sh](../docs/waveguide-opt/netz-16khz/start16.sh). Es prüft zuerst, ob 7 Ebenen höchstens
3 % mehr Zeit kosten, dann folgen 3 Suchen zu je 60 Formen, das Nachrechnen der Sieger und die Berichte.

## Auf dem Mac

Erst starten, wenn H0 und die Kernel-Tests fertig sind. Nie neben einem anderen Metal-Lauf: Die Sperre im Programm
erkennt nur eigene Läufe, nicht Boundary Lab oder andere Messungen.

```sh
cd ~/Desktop/beat-engine-mod
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$PWD/src:$PWD"
wg() { caffeinate -i ~/Desktop/boundary-lab/lab/.venv/bin/python -m waveguide_opt "$@"; }
R=~/Desktop/boundary-lab/lab/waveguide_opt

S=~/Desktop/boundary-lab/lab/solana3d/Solana_quarter_h6.msh

# Erster Lauf: Die Evolution startet nur, wenn der Vorabtest bestanden ist.
wg pretest $R/vorabtest --solana $S --backend metal && wg ga $R/ga_1 --backend metal --seed 1 --budget 600
wg check $R/ga_1 --top 3                                                                  # Sieger auf 1,5-mal feinerem Netz
wg bericht $R/ga_1                                                                        # Bericht mit Bildern

# Anhalten, zum Beispiel bei wenig Akku, und fortsetzen. Greift nach der laufenden Form, also nach etwa 20 s.
touch $R/ga_1/PAUSE
rm $R/ga_1/PAUSE
```

`caffeinate -i` verhindert den Ruhezustand nur bei offenem Deckel. Das Netzteil muss angeschlossen sein.

Zwei Suchen gleichzeitig gehen nur, wenn beide mit `--pair` gestartet sind. Regeln und Messwerte:
[ZWEI-SUCHEN.md](../docs/waveguide-opt/ZWEI-SUCHEN.md).

### Wann der Vorabtest bestanden ist

Die Regeln standen fest, bevor eine der Formen gerechnet war (`pretest.py`). Alle drei müssen erfüllt sein, sonst endet der
Befehl mit Fehlercode 1 und der Lauf startet nicht:

1. **Gleiches Ergebnis wie auf der CPU:** Zwei mitgelieferte Netze, ein grobes (700, 2000, 5000 Hz)
   und eines in normaler Größe (1000, 8000 Hz), weichen höchstens 0,05 / 0,1 /
   0,5 dB ab (bis -6 / -20 / -40 dB), der komplexe Druck bis -20 dB höchstens 1,2 %.
2. **Die Note urteilt sinnvoll:** Solana liegt mindestens 10 Punkte vor jeder von vier absichtlich schlechten Formen
   (fast ohne Waveguide, enges Rohr, enger Trichter, vertikal viel zu eng).
3. **Die Zeit passt:** 600 Formen dauern nach der gemessenen Zeit je Form höchstens 4,5 Stunden.

### Lernender Formenfinder

Erst nach dem Evolutionslauf samt `check` starten, mit demselben Stand von Engine, Geometrie und Note. Nur dann sind die
Läufe vergleichbar, `compare` prüft das. Der Code liegt in einer eigenen festen Kopie, `beat-engine-mod` bleibt unberührt
(`COMMIT` = geprüfter Stand):

```sh
K=~/Desktop/beat-engine-formenfinder
git -C ~/Desktop/beat-engine-mod fetch origin && git -C ~/Desktop/beat-engine-mod worktree add --detach $K COMMIT
cd $K
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
wg() { caffeinate -i ~/Desktop/boundary-lab/lab/.venv/bin/python -m waveguide_opt "$@"; }
R=~/Desktop/boundary-lab/lab/waveguide_opt

for s in 1 2 3; do wg model $R/modell_$s --backend metal --seed $s; done                  # 3 x 60 Formen
for s in 2 3; do wg ga $R/ga_$s --backend metal --seed $s --budget 60; done               # Partner für Startwert 2 und 3
wg compare $R/ga_[123] $R/modell_[123]
for s in 1 2 3; do wg check $R/modell_$s --top 1; wg bericht $R/modell_$s; done
```

Zusammen 300 Formen, bei 12,8 s je Form etwa 65 Minuten (hochgerechnet), dazu das Nachrechnen der Sieger.

#### Was als Erfolg zählt

Festgelegt am 22.12.2026, bevor eine Form des Formenfinders auf dem Mac gerechnet war und ohne das Ergebnis von `ga_1` zu
kennen:

1. **Gleich viele Formen:** `modell_1` bis `modell_3` liegen nach 60 Formen alle vor der Evolution mit gleichem Startwert
   nach 60 Formen (Spalte „best of 60“).
2. **Nützlich:** Der mittlere der drei Endwerte (Median) liegt höchstens 0,5 Punkte unter der Endnote von `ga_1` nach 600.
3. **Hält auf feinerem Netz:** Dasselbe gilt für die `fine_score` der Sieger (Platz 1 je Lauf, aus `check`).

Alle drei erfüllt: Der Formenfinder wird das normale Suchverfahren, mit 2 bis 3 Starts. Nur 1 erfüllt: dieselben Läufe mit
`--budget 120` verlängern und neu bewerten. 1 nicht erfüllt: Die Evolution bleibt.

Drei Starts, weil ein Paar fast nichts sagt: Wären beide Verfahren gleich gut, gewänne der Formenfinder ein Paar mit 50 %
Wahrscheinlichkeit, alle drei mit 12,5 %. Auch drei Paare sind also ein Hinweis, kein Beweis. Zu `ga_1` mit 600 Formen gibt
es nur einen Vergleichslauf.

- Die ersten 12 Formen (`--initial`) sind dieselben Zufallsformen, mit denen die Evolution bei gleichem Startwert beginnt.
- Danach lernt das Programm nach jeder Form neu: Es fasst die Kurven aller gerechneten Formen zu höchstens 100 Grundmustern
  zusammen (PCA), sagt sie mit einem Gauß-Prozess für neue Maße voraus und wendet die echte Note auf die Vorhersage an.
  Gerechnet wird die Form mit der größten erwarteten Verbesserung (Expected Improvement).
- Verspricht keine Form mehr als 0,1 Punkte Gewinn, rechnet es die aussichtsreichste Form abseits der besten. Sonst würde
  es nur noch dem Netzrauschen hinterherschleifen.
- Zwei Starts, weil ein einzelner an einer mittelguten Form hängen bleiben kann.
- Vorhersage und Unsicherheit stehen auf der Platte, bevor die Form gerechnet wird. Anhalten (`PAUSE`), Abbruch und
  Fortsetzen gehen wie bei der Evolution. Mehr Formen: denselben Befehl mit größerem `--budget` wiederholen.

### Übungsplatz mit runden Hörnern

Prüft Änderungen am Finder an runden Hörnern. Aufbau, Regeln und Kontrollen:
[RUNDE-UEBUNGSBANK.md](../docs/waveguide-opt/RUNDE-UEBUNGSBANK.md). Aus dem Repo-Ordner:

```sh
export PYTHONPATH="$PWD/src:$PWD"
rb() { caffeinate -i ~/Desktop/boundary-lab/lab/.venv/bin/python -m waveguide_opt.round_bench "$@"; }
R=~/Desktop/boundary-lab/lab/waveguide_opt/rund_1
LAB=~/Desktop/boundary-lab/lab/axibem

rb control $R --lab $LAB && rb series $R --lab $LAB
```

`control` misst die Zeit je Form und vergleicht mit doppelt so feinem Netz und mit der CPU; passt etwas nicht, startet
`series` nicht. `series` rechnet den bisherigen Stand und die Versuche a bis c und wendet die Regeln selbst an.
Ergebnis: `$R/ergebnis.json`. Nach einem Abbruch denselben Befehl noch einmal starten.

### Sammlung eckiger Hörner

Rechnet 300 Sammelhörner und 40 Prüfhörner, wendet die Regel aus dem Trainingsplan an und legt nur bei Bedarf bis zu
zweimal 100 Formen nach. Einzelheiten: [SAMMLUNG.md](../docs/waveguide-opt/SAMMLUNG.md). In einer eigenen Kopie des
freigegebenen Commits, losgelöst, weil der Lauf 1 bis 1,7 Stunden dauert:

```sh
nohup caffeinate -i bash docs/waveguide-opt/sammlung.sh > /dev/null 2>&1 &
tail -f ~/Desktop/boundary-lab/lab/waveguide_opt/sammlung_1.log
```

Das Skript richtet die Engine ein, prüft, dass sie aus dieser Kopie kommt, und startet `collect`. Ergebnis:
`sammlung_1/sammlung.json`. Nach einem Abbruch denselben Befehl noch einmal starten. Anhalten: `PAUSE` im Ordner
`sammlung_1`.

### Später: Vergleich mit dem Zufall

```sh
for s in 1 2 3; do                                                                        # 3 Paare, je 2 x 600 Formen
  wg ga $R/ga_$s --backend metal --seed $s
  wg random $R/zufall_$s --backend metal --seed $s
done
wg compare $R/ga_? $R/zufall_?
```

- Während eines Laufs nichts im Ordner des Codes ändern, auch kein `git checkout` oder `git pull`.
- Bricht ein Lauf ab, denselben Befehl noch einmal starten. Fertige Formen kommen aus dem Protokoll.
  Das Budget zählt Formen, keine Uhrzeit. Anhalten, Beenden und Fortsetzen ändern das Ergebnis der Suche nicht.
- Pausen stehen mit Beginn, Ende und Dauer in `pauses.jsonl`, getrennt von der Rechenzeit.
- Scheitert eine Rechnung oder hängt sie über 15 Minuten, startet das Programm die Engine neu und versucht dieselbe Form bis
  zu dreimal. Danach lässt es sie ohne Note aus und schreibt sie in `failures.jsonl`. Bei mehr als drei solchen Formen
  stoppt der Lauf, weil dann die Engine kaputt ist und nicht die Form.
- `rescore ALT NEU` bewertet gespeicherte Druckwerte mit geänderten Gewichten neu, ohne zu rechnen. Der Verlauf der Suche
  bleibt dabei der alte, deshalb lässt sich der neue Ordner nicht als Lauf fortsetzen.
- `zweitnote ORDNER` bewertet alle gespeicherten Formen zusätzlich nach der zweiten Note und stellt drei Rangfolgen
  nebeneinander: alte Note, Unruhe, Unruhe und Drift (`zweitnote.md`, `zweitnote.jsonl`). Es ändert keine Datei des Laufs.
  Weniger dB ist besser. Mit = markierte Plätze sind wegen des Netzrauschens nicht vom Besten zu unterscheiden, siehe
  [../docs/waveguide-opt/ZWEITE-NOTE.md](../docs/waveguide-opt/ZWEITE-NOTE.md).
- `steckbrief ORDNER` zeigt zu jedem gespeicherten Horn feste Zahlen neben der Note (`steckbrief.md`, alle Hörner in
  `steckbrief.jsonl`), ohne zu rechnen und ohne eine Datei des Laufs zu ändern. `bericht` zeigt den des Siegers. Was die
  Zahlen heißen: [../docs/waveguide-opt/STECKBRIEF.md](../docs/waveguide-opt/STECKBRIEF.md).
- `netzrauschen ORDNER` misst, ab welchem Abstand zwei Formen nach der zweiten Note wirklich verschieden sind: 8 Formen auf
  1,5-mal feinerem Netz. Nach `check` starten, dessen feine Druckwerte (`fine/`) werden wiederverwendet.
  Für andere, gleich gerechnete Läufe: `zweitnote LAUF --noise-from ORDNER`.
- Was jeder Lauf festhält und warum: [../docs/waveguide-opt/DOKUMENTATION.md](../docs/waveguide-opt/DOKUMENTATION.md). Alle
  Läufe stehen in `$R/versuchsbuch.md`.

## Geprüft in der Cloud (22.12.2026, CPU)

- Das vorhandene Solana-Viertelnetz ergibt über diesen Weg dasselbe wie Boundary Lab auf dem Mac: höchstens 0,0015 dB
  Unterschied bis -40 dB, bei 1018 und 4219 Hz.
- Horizontal und vertikal vertauscht ergibt auf dem 2,2-mal gröberen Netz dieselbe Form auf 0,02 dB (bis -6 dB).
- Grober Probelauf (3-mal gröberes Netz, 4 Frequenzen, je 96 Formen, 1 Startwert): Evolution 89,0, Zufall 85,3 Punkte,
  mit der jetzigen Note nachgerechnet. Das zeigt nur, dass der Ablauf funktioniert. Nebenkeulen hatte dort keine der Formen.
- Im Probelauf und in der Recherche lag die beste Aufweitung an der alten Grenze 1,2. Der Bereich geht jetzt bis 2,0. Dort
  passen 67 % der Zufallsformen in die Front, die Netze bleiben sauber (kleinster Winkel 25°).
- Vorabtest vorab auf der CPU mit 9 Frequenzen (schlechte Formen auf 1,5-mal gröberem Netz): Solana 71,4 Punkte, die
  schlechten Formen 33,8 bis 47,2.

- Lernender Formenfinder gegen Evolution (grobes Netz, wenige Frequenzen, gleiche Startformen): Mit je 60 Formen lag er in
  allen 6 Paaren vorn. Die Endnote der Evolution nach 240 Formen erreichte er mit 60 in 5 von 6 Paaren. Die Evolution war
  selbst erst nach 118 bis 172 Formen auf 0,5 Punkte an ihrem Endwert. Das Modell braucht je Vorschlag etwa 0,3 s.
  Einzelheiten: Versuche 10 bis 14 im [Versuchsbuch](../docs/waveguide-opt/VERSUCHSBUCH.md).

Nicht geprüft: Metal, das feine Netz über alle 25 Frequenzen und die echte Zeit je Form.

## Abschaltbare zweite Suchnote

`--score steady` bei `model`, `ga` und `random` sucht mit einer Note, die auch den Winkel der Diagonale zählt und Sprünge des Winkels
über die Tonhöhe abzieht (`steady.py`). Ohne die Angabe gilt die bisherige Note, auch für alte Laufordner. Ein Ordner gehört immer zu
einer Note, Punkte beider Noten sind nicht vergleichbar. Nicht im Einsatz:
Bei engeren Zielen werden die Hörner zu breit ([Cloud-Test](../docs/waveguide-opt/suchnote/TEST-ERGEBNIS.md)), bei 90 x 90 fiel sie im
[Mac-Vergleich](../docs/waveguide-opt/suchnote/MAC-ERGEBNIS.md) knapp durch.

- `rescore` und `vergleich.py` rechnen auch bei solchen Ordnern mit der bisherigen Note. Der Hinweis im Bericht, wo die meisten Punkte
  fehlen, übergeht die Sprünge.
- Während eines Laufs `steady.py` nicht ändern, auch nicht den Kopftext. Sonst lässt er sich nicht fortsetzen.

## Grenzen

Flache Scheibe als Treiber, keine Öffnungen und Kammern. Über etwa 8 kHz vergleichen die Werte Hörner, sie sagen keinen
echten Treiber voraus ([Begründung](../docs/waveguide-opt/NETZ-16KHZ.md)). Die Scheibe ist als 32-Eck 0,06 dB zu klein, bei allen
Formen gleich; die Note hängt davon nicht ab. Gewichte und Skalen in `scoring.py` sind ein Startvorschlag.

## Tests

```sh
pip install -e ".[dev]" numpy scipy matplotlib pymoo==0.6.2
python -m pytest -q waveguide_opt/tests && ruff check waveguide_opt && ruff format --check waveguide_opt
```
