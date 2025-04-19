# AgentNexus: Intelligent Multi-Agent Document Verification System

A sophisticated multi-agent system for collecting, verifying, and generating medical certificates with human-in-the-loop validation.

## Tech Stack

### Backend
- **Python 3.11**: Core programming language
- **FastAPI**: High-performance API framework
- **SQLAlchemy**: SQL toolkit and ORM
- **Alembic**: Database migration tool
- **PostgreSQL**: Relational database
- **OpenAI & Anthropic**: AI models for agent capabilities
- **Pydantic**: Data validation and settings management
- **Uvicorn**: ASGI server
- **PDF Processing**: pdfminer-six, pdfplumber, PyMuPDF, pypdf
- **OCR**: pytesseract, opencv-python
- **Email**: aiosmtplib, sendgrid
- **Authentication**: supertokens-python, bcrypt
- **Monitoring**: logfire

### Frontend
- **TypeScript**: Programming language
- **React 19**: UI framework
- **Vite**: Build tool
- **Material UI 7**: Component library
- **Framer Motion**: Animation library

### DevOps & Infrastructure
- **Docker**: Containerization
- **Git**: Version control
- **Environment Variables**: Configuration management

## Setup Instructions

### 1. Clone the Repository
```bash
git clone https://github.com/AryanGurav106/AgentNexus.git
cd AgentNexus
```

### 2. Create and Activate Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# For Windows:
venv\Scripts\activate
# For Linux/Mac:
source venv/bin/activate
```

### 3. Install UV (Fast Python Package Installer)
```bash
# For Windows (using PowerShell):
pip install uv

# For Linux/Mac:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 4. Install Dependencies
```bash
uv pip install -r requirements.txt
```

### 5. Configure Environment Variables
Create a `.env` file in the root directory with the following variables:
```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=your_base_url
OPENAI_MODEL_NAME=your_model_name
VERIFICATION_EMAIL=your_email
VERIFICATION_EMAIL_PASSWORD=your_app_password
LOGFIRE_TOKEN=your_logfire_write_token  # For logging and monitoring
```

### 6. Frontend Setup
```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

### 7. Run the Application
```bash
# Navigate back to the root directory (if you were in the frontend directory)
cd ..

# Start the backend API server
python -m src.api.main

# Or run the full application with orchestrator
python -m src.main
```

### 8. Docker Setup (Alternative)
```bash
# Build the Docker image
docker build -t agentnexus .

# Run the container
docker run -p 8000:8000 --env-file .env agentnexus
```

## Accessing the Application

- **Backend API**: http://localhost:8000
- **Frontend UI**: http://localhost:5173
- **API Documentation**: http://localhost:8000/docs

## System Components

- **Data Collection Agent**: Gathers patient information
- **General Verification Agent**: Verifies general information
- **Medical Verification Agent**: Verifies medical information
- **Certification Agent**: Generates final certificates

## Features

- Selective verification (general/medical/both)
- Human-in-the-loop validation
- Efficient data collection
- Comprehensive logging
- Robust error handling

## Note
Make sure you have Python 3.8+ installed on your system before starting the setup process.

## Overview

NexusAI is an advanced document verification system that leverages a network of specialized AI agents working in harmony to ensure the accuracy and authenticity of medical certificates. Each agent operates as a node in our intelligent verification network, bringing unique expertise to the validation process.

## Key Components

### Agents

1. **Data Collection Agent (DCA)**
   - Collects patient information from various document sources
   - Handles both general and medical information gathering
   - Processes document paths and extracts relevant data

2. **General Verification Agent (GVA)**
   - Verifies general patient information
   - Integrates with government APIs and DigiLocker for identity verification
   - Ensures compliance with general documentation requirements

3. **Medical Verification Agent (MVA)**
   - Specializes in medical information verification
   - Communicates with healthcare providers for medical report verification
   - Validates medical documentation and diagnoses

4. **Certification Agent (CA)**
   - Generates final medical certificates
   - Ensures proper formatting and compliance
   - Handles certificate storage and management

### Core Features

- **Selective Verification**: Choose which aspects need verification (general, medical, or both)
- **Human-in-the-Loop Validation**: Manual review and approval process
- **Efficient Data Collection**: Smart data gathering that only collects what's needed
- **Comprehensive Logging**: Detailed logging for tracking and debugging
- **Error Handling**: Robust error management and reporting

## Workflow

1. **Initial Data Collection**
   - System fetches document paths
   - DCA collects required information

2. **Verification Process**
   - GVA verifies general information
   - MVA verifies medical information
   - Both verifications can run independently or together

3. **Human Validation**
   - Results are displayed for review
   - Options to:
     - Accept and continue
     - Partially reject with specific verification needs
     - Completely reject with reason

4. **Certificate Generation**
   - Once all verifications pass
   - CA generates the final certificate
   - Certificate is saved with proper formatting

## Configuration

The system can be configured through environment variables and the validation handler settings. Key configuration options include:

- Terminal-based validation interface
- Logging preferences
- API endpoints and credentials
- Verification timeouts and retries

## Error Handling

The system implements comprehensive error handling:
- API communication errors
- Data validation failures
- Verification timeouts
- File processing errors
- Email communication issues

## Logging

Detailed logging is implemented using logfire:
- Operation tracking
- Error reporting
- Verification status updates
- System state changes

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
