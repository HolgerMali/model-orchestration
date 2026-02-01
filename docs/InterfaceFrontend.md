# Frontend Interface Definition (SSE Protocol)

## Overview
Communication between the Python Engine (Backend) and a Frontend relies on **Server-Sent Events (SSE)**. This allows the backend to push real-time updates (thoughts, tool outputs, questions) to the UI as they happen.

## Connection
- **Endpoint**: `/api/v1/stream/{session_id}`
- **Method**: `GET`
- **Headers**: `Accept: text/event-stream`

## Event Types

The backend sends events in the format:
```text
event: <EventName>
data: <JSON Payload>
```

### 1. `thought` (Reasoning Steps)
Emitted when the LLM is "thinking" or planning next steps.
```json
{
  "step": 1,
  "content": "Checking if the file exists locally...",
  "timestamp": "2026-01-30T10:00:01Z"
}
```

### 2. `tool_call` (Action Execution)
Emitted when the agent decides to run a tool.
```json
{
  "tool_name": "list_directory",
  "parameters": {
    "directory_path": "."
  },
  "status": "started",
  "timestamp": "2026-01-30T10:00:05Z"
}
```

### 3. `tool_result` (Action Output)
Emitted when a tool finishes execution.
```json
{
  "tool_name": "list_directory",
  "output": "Contents: main.py, requirements.txt",
  "status": "success", 
  "duration_ms": 150
}
```

### 4. `human_interaction` (Question to User)
**CRITICAL**: Emitted when the agent needs user input (e.g., confirmation or missing info). The frontend must verify this and provide an input field.
```json
{
  "question_id": "req_12345",
  "text": "The file 'data.csv' is missing. Should I create it or stop?",
  "options": ["Create it", "Stop"],
  "default": "Stop"
}
```
*Response requires a POST to `/api/v1/interact/{question_id}`*

### 5. `error` (Recoverable or Fatal)
```json
{
  "code": "PERMISSION_DENIED",
  "message": "Cannot write to /etc/passwd",
  "fatal": false
}
```

### 6. `final_result` (Completion)
Emitted when the task is done.
```json
{
  "content": "I have successfully analyzed the data. The result is 42.",
  "files_created": ["analysis.txt"]
}
```
