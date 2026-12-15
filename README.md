# Shashwat's AI

### Intelligent Personal Offline AI Assistant

![Version](https://img.shields.io/badge/Version-1.7.0-blue)
![Python](https://img.shields.io/badge/Python-Backend-yellow)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)
![Ollama](https://img.shields.io/badge/Ollama-Local_AI-black)
![Docker](https://img.shields.io/badge/Docker-Sandbox-2496ED)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)

## Overview

Shashwat's AI is a personal offline AI assistant designed to provide intelligent conversations, programming assistance, mathematical problem-solving, document analysis and multilingual voice interaction.

The application uses locally hosted AI models through Ollama, reducing dependency on cloud-based AI services and paid APIs.

## Key Features

- Intelligent automatic AI model selection
- Real-time streaming responses
- Programming assistance across multiple languages
- Mathematical verification using SymPy
- Persistent conversation history
- Cross-conversation memory retrieval
- Retrieval-Augmented Generation (RAG)
- PDF, DOCX and text document analysis
- Semantic document search
- Docker-based sandboxed code execution
- Automatic code correction
- Custom test case validation
- Dedicated Code Studio
- SQLite query execution
- Multilingual speech recognition
- Offline text-to-speech
- Dark and light themes
- Personalized branding
- One-click application launcher

## AI Models

| Model | Purpose |
|---|---|
| Qwen2.5-Coder 3B | Fast programming assistance |
| Qwen2.5-Coder 7B | Advanced programming assistance |
| Qwen3.5 4B | General intelligence |
| Nomic Embed Text | Document embeddings |
| Whisper Base | Speech recognition |

## Supported Programming Languages

- Python
- C
- C++
- Java
- JavaScript
- SQL (SQLite)

## Voice Intelligence

The application uses Faster-Whisper for local speech recognition and Windows SAPI5 for speech synthesis.

Speech recognition supports:

- English
- Hindi
- Marathi
- Automatic language detection

Speech synthesis languages depend on installed Windows voices.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Uvicorn |
| AI Inference | Ollama |
| Database | SQLite |
| Mathematical Engine | SymPy |
| Document Intelligence | RAG, Nomic Embeddings |
| Code Execution | Docker |
| Speech Recognition | Faster-Whisper |
| Speech Synthesis | pyttsx3, Windows SAPI5 |
| Version Control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[React User Interface] --> B[FastAPI Backend]
    B --> C[Intelligent Model Router]
    C --> D[Ollama AI Models]
    B --> E[Memory Engine]
    E --> F[SQLite Database]
    B --> G[Document RAG Engine]
    G --> H[Vector Store]
    B --> I[Mathematical Engine]
    B --> J[Code Studio]
    J --> K[Docker Sandbox]
    B --> L[Voice Intelligence]
    L --> M[Faster-Whisper]
    L --> N[Windows SAPI5]
```

## Project Structure

```text
NexusAI/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── model_router.py
│   ├── memory_engine.py
│   ├── math_engine.py
│   ├── code_engine.py
│   ├── execution_engine.py
│   ├── test_engine.py
│   ├── language_engine.py
│   ├── sql_engine.py
│   ├── debug_engine.py
│   ├── programming_api.py
│   ├── document_engine.py
│   ├── embedding_engine.py
│   ├── vector_store.py
│   ├── rag_engine.py
│   ├── voice_engine.py
│   └── voice_api.py
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
├── sandbox/
│   ├── cpp/
│   ├── java/
│   ├── javascript/
│   ├── Dockerfile
│   └── runner.py
├── data/
├── .gitignore
├── README.md
├── Start_NexusAI.bat
└── Start_NexusAI.ps1
```

The data directory is used locally and excluded from version control.

## Development Environment

The project was developed on:

- ASUS TUF Gaming F15
- Intel Core i5-11400H
- NVIDIA GeForce RTX 3050 Laptop GPU
- 8 GB RAM
- Windows 11

## Prerequisites

- Python
- Node.js and npm
- Ollama
- Docker Desktop with WSL2
- Git
- Windows 11

## Running the Application

After installing the required dependencies, downloading the AI models and building the Docker sandbox images, start the application using the following commands.

### Start Backend

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Start Frontend

Open another terminal:

```powershell
cd frontend
npm.cmd run dev
```

### Access the Application

Frontend:

http://localhost:5173

Backend API documentation:

http://127.0.0.1:8000/docs

Backend health status:

http://127.0.0.1:8000/health

## Privacy and Security

- AI inference is performed locally.
- Personal conversation history is stored locally.
- Private documents are excluded from GitHub.
- Code execution uses restricted Docker containers.
- No paid AI API keys are required.
- Internet access is required for initial dependency and model downloads.

Docker isolation reduces execution risks but does not guarantee absolute security.

## Limitations

- AI-generated responses may contain inaccuracies.
- Performance depends on available hardware resources.
- Mathematical verification supports selected operations.
- Code verification cannot guarantee correctness for every input.
- Voice synthesis depends on installed Windows voices.

## Future Enhancements

- iPhone and Android integration
- Progressive Web App support
- Secure mobile connectivity
- Image understanding
- Advanced multimodal intelligence
- Improved reasoning capabilities

## Developer

**Shashwat Gandhi**

Department of Information Technology

Vishwakarma Institute of Technology, Pune

## Project Status

Current Version: **v1.7.0**

Desktop implementation with voice intelligence.

Mobile integration is planned for v1.8.

---

Developed by Shashwat Gandhi.