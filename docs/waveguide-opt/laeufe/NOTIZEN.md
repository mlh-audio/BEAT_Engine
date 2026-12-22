# Notizen zu den Läufen (von Hand)

`versuchsbuch.md` wird automatisch erzeugt und überschrieben, deshalb stehen Besonderheiten hier.

- **ga_1, 22.12.2026:** Nach 286 von 600 Formen um 08:52 Uhr per SIGTERM beendet, weil die Claude-Sitzung auf dem Mac pausiert wurde.
  Um 09:23 Uhr mit demselben Befehl und demselben Commit (6399895) fortgesetzt. Keine fertige Form verloren, 31 Minuten Stillstand.
  Seitdem laufen lange Läufe losgelöst von der Sitzung (`start_ga1.sh`, `nach_ga1.sh`: danach `check --top 3` und `bericht`).
- **ga_1, Löser:** Bei einer von 600 Formen (Nr. 558, 81,90 Punkte, nicht unter den Besten) brach GMRES ab und der Löser rechnete
  sie mit LU, also direkt. Alle anderen liefen mit GMRES durch.
