# Konzept: Job Execution & Task Management Framework

## 1. Vision
Ein robustes, transparentes und isoliertes System zur Ausführung komplexer LLM-Aufgaben unter Einhaltung von Sicherheits- und Budget-Leitplanken. Das System trennt strikt zwischen **Strategie** (Orchestrator) und **Exekutive** (Worker).

## 2. Workspace-Hierarchie
Jeder Job erhält einen physisch isolierten Workspace:
- `workspace/{session_id}/`
    - `todo/plan.md`: Die "Single Source of Truth". Mensch- und KI-lesbare Checkliste. Verwaltet vom Orchestrator.
    - `knowledge/`: Zentraler Speicher für erarbeitetes Wissen und Zwischendaten.
    - `output/`: Finale Artefakte (Code, Berichte). Alle Worker-Ergebnisse landen hier.
    - `logs/session.log`: Detaillierter Blackbox-Recorder aller Interaktionen inkl. Modellnamen und Tool-Traces.

## 3. Command & Control (Workflow)
- **Lead System Architect**: Der Orchestrator agiert als Architekt und zerlegt Aufgaben in eine `plan.json`. Jeder Schritt enthält einen vollständigen, kontextualisierten Prompt für den Worker (XML-basiert).
- **Controller/Worker Trennung**: Der Python-Hauptprozess (Controller) iteriert über den Plan und startet isolierte `AgentLoop` Instanzen (Worker) pro Task.
- **Plan-Hoheit & Schutz**: Nur der Controller darf `plan.md` und `plan.json` ändern. Workern ist der Schreibzugriff auf das `todo/` Verzeichnis systemseitig untersagt.
- **Progress Monitoring**: Ein LLM-basierter Diagnose-Agent prüft die Historie auf kognitive Loops und gibt dem Worker bei Bedarf "Advice" zur Selbstkorrektur.
- **Dynamic Re-Planning**: Schlägt ein Worker permanent fehl, analysiert der Architect den Error-Log und aktualisiert den restlichen Plan dynamisch.
- **Resilientes Parsing**: Ein State-Machine-basierter Parser extrahiert zuverlässig JSON-Tool-Aufrufe, auch wenn diese in Text eingebettet sind.

## 4. Model Discovery & Guardrails
- **Grounded Evaluation**: Modelle werden basierend auf technischen Metadaten (Context, Tool-Support) durch eine Richter-KI bewertet.
- **ModelSearchTool**: Ermöglicht Agenten das Durchsuchen der lokalen `data/models.db` nach Kosten, Fähigkeiten und `MODEL_FREE` Status.
- **Path Guardrails**: Strengste Pfad-Validierung (`pathlib.parents`) verhindert Ausbrüche aus dem Workspace.

## 5. Lifecycle Management
- **Persistence**: Sessions werden in `plan.json` inkl. Status pro Step gespeichert und können jederzeit fortgesetzt werden.
- **Non-blocking I/O**: Session-Updates erfolgen asynchron in Hintergrund-Threads für maximale Performance.
- **API Resilienz**: Implementierung von automatischen Retries mit exponentiellem Backoff bei API-Fehlern (404, 429, 5xx) verhindert den Abbruch komplexer Workflows durch Infrastrukturprobleme.
- **Process Tracking**: Jobs werden in `data/jobs.db` mit PID, Status und einem 60-Sekunden-Heartbeat überwacht.

## 6. Frontend & Monitoring
- **Live GUI**: Optionale Tkinter-Fenster zeigen Logs in Echtzeit mit farbigen Tags (PROMPT, RESPONSE, ERROR) an.
- **CLI**: Umfangreiche Monitoring-Befehle (`python main.py jobs list`).
