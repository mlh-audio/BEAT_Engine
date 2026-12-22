# Entwurf H1, H2 und Metal-Kernel-Test

Stand 22.12.2026, Basis `metal-0.10` (Engine 0.10.0). Entwurf vor dem Gate von H0, am Engine-Code ist nichts geändert.

## Ergebnis

1. **H1 zuerst bauen.** Bei `xy` rechnet der neue Kernel nach Modell 1,23× schneller als die vier heutigen Durchgänge
   und bewegt 86 % weniger Daten im Block-Puffer. Das Gate (Viertel-Solana ≥ 1,1×) ist erreichbar, sobald der
   Paar-Kernel mindestens die Hälfte der Assemblierung ausmacht.
2. **H2 mit zwei Frequenzen schafft sein Gate (≥ 1,2×) voraussichtlich nicht.** Der Paar-Kernel gewinnt nach H1 nur
   noch 1,20 bis 1,23×, er müsste also 90 bis 98 % der Assemblierung ausmachen. Drei und vier Frequenzen brauchen mehr
   Register, als ein Thread hat. H2 nur bauen, wenn der Kernel-Versuch auf dem Mac mehr zeigt als das Modell.
3. **Sinus und Kosinus sind der größte Einzelposten:** 29 % des heutigen Paar-Kernels, 35 % nach H1, 42 % nach H2.
   Beide Funktionen haben dasselbe Argument, werden aber getrennt gerechnet. Metal.jl bietet den gemeinsamen Aufruf
   schon an, der Versuch geht also ohne neue Sprache.
4. **Paar-Kernel direkt in Metal Shading Language (MSL): als Messung aufnehmen, nicht als eigenen Umbau.** Das Modell
   sieht höchstens 1,07× gegen heute, mehr als die Hälfte davon geht auch in Julia. Übernehmen nur, wenn MSL die beste
   Julia-Variante auf dem Mac um mindestens 10 % schlägt.

Alle Tempo-Zahlen sind Modellwerte, nichts davon ist auf der GPU gemessen.

## Was der Kernel heute tut

`_metal_fused_pair_blocks_kernel!` läuft je Chunk einmal pro Spiegelbild, bei `xy` also viermal. Danach laufen
`fused_rhs` und `fused_lhs` je einmal pro Chunk. Mit der Sechs-Punkt-Regel (Ordnung 4, Standard) sind das je Paar und
Bild 36 Punktpaare mit je einer Wurzel, einem Sinus und einem Kosinus.

Drei Dinge fallen beim Zusammenlegen weg:

- **Block-Verkehr:** Bild 1 schreibt 24 Werte, jedes weitere liest und schreibt 24. Bei `xy` sind das 168 Werte je Paar,
  mit H1 noch 24. Beim Viertel-Solana (4.689 Knoten, geschätzt 9.300 Elemente) sind es rund 58 GB je Frequenz gegen
  8 GB. Bei nominal 400 GB/s wären das 0,15 s gegen 0,02 s, gemessen sind 0,65 s für die ganze Assemblierung.
- **3x3-Ausmultiplizieren:** heute je Testpunkt und Bild, künftig je Testpunkt einmal nach der Summe über die Bilder.
- **Gemeinsame Geometrie:** Quellpunkt laden, Quadrate und Teilprodukte der Abstände.

Die Wurzel und Sinus/Kosinus bleiben je Bild nötig. Mehr als etwa 1,2× ist rechnerisch deshalb nicht zu holen.

## Modellwerte

Methode: Original und Prototyp mit Metal.jl 1.11.1 in der Cloud zu Metal-Zwischencode übersetzt, Befehle je Paar
gezählt und mit Taktzahlen aus [metal-benchmarks](https://github.com/philipturner/metal-benchmarks) gewichtet (Sinus und
Kosinus je 14,28, Wurzel 8, übrige Rechen- und Ganzzahlbefehle 1). Speicherzugriffe sind nicht eingerechnet.
Register: größte Zahl gleichzeitig benötigter 32-Bit-Werte je Thread nach einer einfachen Umsortierung. Apples Compiler
sortiert selbst, das ist also ein Anhaltspunkt und keine Messung.

Sechs-Punkt-Regel:

| Kernel | Takte je Paar und Frequenz | gegen Original | gegen H1 | Register |
|---|---:|---:|---:|---:|
| Original `off` / `x` / `xy` | 3.578 / 7.169 / 14.351 | | | 52 |
| H1 `off` | 3.502 | 1,02× | | 52 |
| H1 `x` | 6.302 | 1,14× | | 77 |
| H1 `xy` | 11.712 | 1,23× | | 81 |
| H1+H2 `off`, 2 Frequenzen | 2.851 | 1,26× | 1,23× | 93 |
| H1+H2 `off`, 3 Frequenzen | 2.645 | 1,35× | 1,32× | 133 |
| H1+H2 `off`, 4 Frequenzen | 2.542 | 1,41× | 1,38× | 173 |
| H1+H2 `x`, 2 Frequenzen | 5.196 | 1,38× | 1,21× | 137 |
| H1+H2 `xy`, 2 Frequenzen | 9.727 | 1,48× | 1,20× | 142 |

Einordnung der Register: Ein Thread hat höchstens [128](https://github.com/dougallj/applegpu), darüber wird in den
Speicher ausgelagert. Der Registersatz eines GPU-Kerns fasst rund 208 KB. Laut metal-benchmarks braucht volle Auslastung
etwa 24 SIMD-Gruppen je Kern, das sind höchstens rund 69 Register je Thread. H1 liegt mit 77 bis 81 leicht darüber und
kann einen Teil des Gewinns verlieren.

Nötiger Anteil des Paar-Kernels an der Assemblierung, damit das Gate rechnerisch hält:

| Umbau | Gate | `off` | `x` | `xy` |
|---|---|---:|---:|---:|
| H1 gegen Original | 1,1× | nicht erreichbar | 75 % | 49 % |
| H2 (2 Frequenzen) gegen H1 | 1,2× | 90 % | 95 % | 98 % |

Der gesparte Block-Verkehr kommt bei H1 dazu und ist hier nicht eingerechnet. H2 spart ihn nicht.

## Genauigkeit

`check_prototype_cpu.jl` rechnet alle regulären Paare und Bilder von `sample_quarter.msh` (798 Flächen, `xy`) mit
beiden Kerneln auf der CPU:

| Relative Abweichung der Matrix | 1 kHz | 8 kHz | 16 kHz |
|---|---:|---:|---:|
| Prototyp gegen Original, beide float64 | 7e-16 | 1e-15 | 6e-15 |
| Original float32 gegen float64 | 2,3e-7 | 1,3e-6 | 4,2e-6 |
| H1 float32 gegen float64 | 3,2e-7 | 1,4e-6 | 3,9e-6 |
| H1+H2 float32 gegen float64, zwei Frequenzen | 3,2e-7 | 1,4e-6 | 3,9e-6 |

Die Umformung ist algebraisch exakt, der Rundungsfehler ist praktisch so groß wie heute. Das deckt die singulären Paare,
Metals schnelle Sinus- und Wurzelfunktionen und den Löser nicht ab.

Das Gate „relativ ~1e-6“ im Plan passt bei hohen Frequenzen nicht: Schon das Original weicht bei 16 kHz um 4e-6 von
float64 ab. Vorschlag: Der Fehler des neuen Kernels gegen float64 darf nicht größer sein als der des Originals, und der
Druck muss im Löser-Rauschen bleiben. `validate_metal_fused_burton_miller.jl` prüft mit 5e-6 und kann bei hohen
Frequenzen aus demselben Grund knapp werden.

## Umbau H1

Der Kernel steht in `prototype_kernels.jl` (`_metal_fused_multi_pair_blocks_kernel!` mit einer Frequenz).

- **Summieren:** D und H werden schon je Punktpaar zu einem Koeffizienten `u` verrechnet, S und K' zu `v`. Der
  singuläre Kernel macht das bereits so. Alle Bilder addieren in dieselben Summen.
- **Rotationsterm:** Ein Spiegelbild ändert am Rotationsvektor nur Vorzeichen je Achse. Drei komplexe Summen der
  Green-Funktion ersetzen deshalb die 3x3-Produkte je Bild.
- **Ausgelassene Paare:** Jedes Bild hat eine eigene Liste singulärer Paare. Der Kernel gewichtet das Bild dort mit 0,
  statt den Thread zu beenden. Der Schutz bei Abstand 0 verhindert dabei `0 * Inf`.

Änderungen in der Engine:

| Stelle | Änderung |
|---|---|
| `BeatEngineMetalFusedKernels.jl` | neuer Kernel; der alte bleibt für `off` und die gekoppelte Assemblierung |
| `_launch_metal_fused_pair_kernels!` | bei Symmetrie ein Dispatch je Chunk statt der Schleife über `transforms` |
| `assemble_burton_miller_neumann_system_metal` | Paarlisten der Bilder übergeben statt sechs Vorzeichen je Bild |
| `MetalRegularAssemblyCache` | die bis zu drei Paarlisten zu einem Puffer mit Offsets zusammenfassen und mit dem Cache freigeben |
| Vorkompilierung | `MetalKernelSignatures.jl` auf dem Mac neu erzeugen, `MetalHostPrecompile.jl` anpassen (Kernel, Startfunktion) |
| `BeatEngineSweepOverlap.jl` | Das Zeitmodell rechnet mit Kosten proportional zur Zahl der Bilder. Neu kalibrieren, sonst entscheidet es falsch über die Überlappung |

Der Prototyp übergibt die Paarlisten als Tupel. Für die Engine ist der gemeinsame Puffer vorzuziehen, weil einzeln
gebundene Puffer in Metal.jl der erprobte Weg sind.

Verworfen: die Bilder als Laufzeitschleife je Testpunkt. Das sollte Register sparen, kam in der Auszählung aber auf 77
statt 81 und nur auf 1,12× statt 1,23×. Der Rückfall bei Registerproblemen ist, `xy` in zwei Dispatches mit je zwei
Bildern zu teilen: 1,14× statt 1,23×, 72 statt 24 Werte Block-Verkehr. Dafür braucht der Kernel wieder den Modus „addieren“.

Später möglich: Die gekoppelte Assemblierung läuft noch je Bild durch Paar- und beide Sammel-Kernel. Mit demselben
Kernel fielen bei `xy` auch drei von vier Sammelläufen weg.

## Umbau H2

Derselbe Kernel mit `NF = 2`. Die Geometrie wird je Punktpaar einmal gerechnet, je Frequenz bleiben Phase,
Sinus/Kosinus und 30 Summen über die Testpunkte. Diese Summen sind der Grund für den Registerdruck.

- **Geometrie ausdrücklich einmal rechnen.** Ein erster Prototyp verließ sich auf den Compiler, der wiederholte
  Wurzeln aber nicht zusammenfasst.
- **Assemblierung in Paketen:** Eingang sind zwei Wellenzahlen und zwei Anregungssätze, Ausgang zwei Systeme in der
  heutigen Form. Löser und Feldauswertung bleiben unverändert, bei ungerader Anzahl läuft die letzte Frequenz einzeln.
- **Sammeln:** Die Kernel bekommen einen Komponenten-Offset (0 oder 24) und laufen je Frequenz einmal. Singuläre
  Paare bleiben je Frequenz.
- **Speicher:** Der Block-Puffer wächst bei gleicher Chunk-Breite von 512 MB auf 1 GB. Je Frequenz kommt ein
  N×N-System dazu, beim vollen Solana (18.308 Knoten) 2,7 GB. Die Tiefe der Überlappung muss in Paketen zählen.
- **Zwei Treiber:** `BeatEngineCompiledDriver.jl` und `BeatEngineDriver.jl` erzeugen Systeme einzeln und brauchen beide
  den Paketweg. Metal nutzt für alle Frequenzen dieselbe Regel, Pakete sind also immer möglich.

Wenn die Register nicht reichen, könnten die Summen in den Threadgroup-Speicher. Bei 16×16 Threads und zwei Frequenzen
wären das 60 KB und damit mehr als die 32 KB, die Metal erlaubt. Es ginge nur mit kleineren Gruppen, etwa 8×8.

## Metal-Kernel-Test (MSL)

Marvins Kandidat vom 22.12.2026: denselben Paar-Kernel in Apples GPU-Sprache schreiben und gegen Julia messen.

**Was der Test klärt.** Julia und MSL erzeugen beide Metal-Zwischencode, den danach derselbe Apple-Compiler in
Maschinencode übersetzt. Unterschiede können also nur aus dem Zwischencode kommen. Zwei sind bekannt:

- **Multiplizieren und Addieren in einem Befehl (FMA):** Julia erlaubt das nur, wo Fast-Math markiert ist. Bei den
  Vektorsummen und den 3x3-Blöcken fehlt die Markierung. MSL erlaubt es im ganzen Kernel.
- **Sinus und Kosinus:** `Base.FastMath.sincos_fast` ruft in Metal.jl 1.11.1 dieselbe Metal-Funktion auf wie `sincos`
  in MSL. Dafür braucht es MSL nicht.

| Variante, Sechs-Punkt-Regel, `off` | Takte je Paar (Modell) | gegen Original |
|---|---:|---:|
| Original | 3.578 | |
| Julia mit FMA | 3.434 | 1,04× |
| Fast-Math im ganzen Kernel, wie bei MSL | 3.348 | 1,07× |
| Original mit gemeinsamem Sinus/Kosinus, falls das Paar halb so viel kostet | 3.064 | 1,17× |

Der Faktor „halb so viel“ ist eine Annahme. Was Apples Compiler sonst aus MSL macht, etwa bei der Registervergabe, sieht
das Modell nicht. Genau das ist der Grund zu messen.

**Verhältnis zu H1.** H1 spart Rechenschritte, MSL ändert nur die Übersetzung. Die Gewinne addieren sich kaum: Der
H1-Kernel nutzt FMA schon weitgehend, volles Fast-Math brächte dort noch 1 %. Gemeinsamer Sinus/Kosinus wirkt dagegen
auch nach H1, unter derselben Annahme von 1,23× auf 1,49×. Reihenfolge also: H1 in Julia bauen, dann Sinus/Kosinus, MSL
nur bei deutlichem Vorsprung und dann gleich als H1-Kernel.

**Prototyp.** `pair_kernel.metal` ist der heutige Kernel eins zu eins, ein Durchgang je Bild, wahlweise mit `sincos`. Als
C++ übersetzt stimmt er auf der CPU mit dem Original überein: bei 16 kHz 3,9e-6 Abweichung von float64, das Original
4,2e-6. `compare_kernels_metal.jl` übersetzt ihn auf dem Mac über Metal.jl und misst ihn abwechselnd mit vier
Julia-Varianten (Original, FMA, Sinus/Kosinus, beides) und dem H1-Kernel. Es gibt Median, Spanne, Abweichung der Blöcke und
die zulässige Threadzahl aus. Das Skript lädt in der Cloud bis zur Prüfung auf eine GPU, gelaufen ist es noch nicht.

**Einbau, falls MSL gewinnt:**

| Thema | Folge |
|---|---|
| Rundung | MSL übersetzt standardmäßig mit Fast-Math. Summen dürfen umsortiert werden, also Prüfung wie bei H1 gegen float64 und Löser-Rauschen |
| Wartung | Dieselben Formeln stehen dann in zwei Sprachen. Die gekoppelte Assemblierung nutzt weiter den Julia-Kernel. Der CPU-Vergleich müsste in die Tests |
| Paket | Die Vorkompilierung der Engine erfasst nur Julia-Kernel. MSL würde beim ersten Start auf dem Gerät übersetzt oder als fertige `.metallib` mitgeliefert, die man mit Xcode baut |
| Quadraturregel | Punkte und Gewichte stecken als Konstanten im Kernel, je Regel und Schreibmodus eine eigene Übersetzung |
| Einbindung | Starten in der gemeinsamen Befehlsfolge von Metal.jl braucht interne Funktionen, die sich mit einer neuen Version ändern können. Metal.jl ist auf 1.11.1 festgelegt |
| Upstream | Ein zweiter Kernel in anderer Sprache ist schwerer an JWSound zurückzugeben |

## Risiken

| Risiko | Folge | Gegenmittel |
|---|---|---|
| Register bei H1 über der Schwelle | weniger als 1,23× | Kernel-Versuch vor dem Umbau, sonst zwei mal zwei Bilder |
| Paar-Kernel ist speichergebunden | Modellwerte gelten nicht; H1 gewinnt eher mehr, H2 weniger | Limiter aus H0 |
| CPU-Lösung bremst nach H1 | Wandzeit sinkt weniger als die Assemblierung | A und S je Fall vergleichen |
| Vergessene Kernel-Signatur | erster Lauf langsam | `metal_kernel_coverage_tests.jl` |
| Falsches Vorzeichen eines Bildes | Fehler ohne Absturz | CPU-Vergleich hier, danach `validate_metal_symmetry.jl` |

Zur Wandzeit: Mit Überlappung zählt je Frequenz grob das Maximum aus Assemblierung und Lösung. Beim Viertel-Solana ist
Platz (0,65 s gegen 0,21 s). Beim Solana-Beispiel (0,80 s gegen 0,4 bis 0,9 s) und beim vollen Solana (4,1 bis 4,5 s
gegen 2,0 bis 3,7 s) bremst bald die CPU, dort hilft H4 mehr.

## Zahlen, die H0 liefern muss

Je Referenzfall, mit Elementzahl, Symmetrie und Quadraturordnung:

1. **Zeitanteile** `fused_pairs`, `fused_rhs`, `fused_lhs`, singulär und Rest (`BLAB_METAL_GATHER_TIMING=1`, eigener Lauf).
2. **Bild 1 gegen Bilder 2 bis 4** aus dem Metal System Trace: zeigt, was Lesen und Addieren der Blöcke kostet.
3. **Limiter des Paar-Kernels:** ALU, Puffer lesen/schreiben, Occupancy, ausgelagerte Register, Bandbreite.
4. **`maxTotalThreadsPerThreadgroup`** der Pipeline für Original und Prototyp. Der Wert sinkt, wenn ein Kernel mehr
   Register braucht.
5. **Assemblierung und Lösung je Frequenz** mit und ohne Überlappung (`BLAB_METAL_PIPELINE=0`).
6. **Kernel-Versuch** nach H0 mit `compare_kernels_metal.jl`, je einmal `off`, `x` und `xy`, dazu ein Referenznetz: H1, H2,
   FMA, Sinus/Kosinus und MSL gegen das Original.
7. **Größter Fehler** von Metals schnellem Sinus und Kosinus, getrennt und gemeinsam, bis `k·r` = 300.

## Entscheidung nach H0

| Messung | Folge |
|---|---|
| Paar-Kernel ≥ 50 % der Assemblierung bei `xy` oder Bilder 2 bis 4 deutlich teurer als Bild 1 | H1 bauen |
| Paar-Kernel < 50 % und Bilder gleich teuer | H1 zurückstellen, Sammel-Kernel ansehen |
| Prototyp mit 2 Frequenzen ≥ 1,3× gegen H1 und Paar-Kernel ≥ 72 % | H2 bauen |
| sonst | H2 streichen |
| Sinus/Kosinus gemeinsam deutlich billiger | in Julia umsetzen, eigener PR, weil sich Rundung und Ergebnis ändern |
| Julia mit FMA außerhalb der Streuung schneller | in den H1-Kernel übernehmen |
| MSL ≥ 10 % schneller als die beste gleichartige Julia-Variante | H1-Kernel zusätzlich in MSL schreiben und erneut messen |
| MSL darunter | bei Julia bleiben |
| Lösung länger als Assemblierung | H4 vorziehen |

## Reihenfolge für H1

1. `compare_kernels_metal.jl` auf dem Mac: Kernel allein messen, Blöcke gegen den alten Kernel vergleichen.
2. Kernel, gemeinsame Paarliste und Startfunktion einbauen, `off` unverändert lassen.
3. Signaturen erzeugen, Tests aus `CLAUDE.md` laufen lassen, Zeitmodell neu kalibrieren.
4. Referenzfälle und Benchmark aus H0, Entscheidungsnotiz, Review, PR gegen `metal-0.10`.
