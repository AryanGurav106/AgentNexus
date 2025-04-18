from fastapi import FastAPI, UploadFile, File, Form, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import os
import base64
import asyncio
import traceback
from pydantic import BaseModel
import shutil
from dataclasses import asdict, dataclass
import uvicorn
import uuid

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import orchestrator and verification routes
from src.core.orchestrator import Orchestrator, DateTimeEncoder, Step, StreamResponse
from src.server.verification_routes import router as verification_router

# Get document storage directory from environment or use default
DOCS_DIR = os.getenv("DOCS_DIR", "docs_for_demo")

# Make sure the path is absolute
if not os.path.isabs(DOCS_DIR):
    DOCS_DIR = os.path.abspath(DOCS_DIR)
    print(f"Using absolute path for documents directory: {DOCS_DIR}")

# Create directories if they don't exist
try:
    os.makedirs(DOCS_DIR, exist_ok=True)
    print(f"Document storage directory created/confirmed at: {DOCS_DIR}")
    
    # Test if directory is writable by creating a test file
    test_file_path = os.path.join(DOCS_DIR, ".test_write")
    with open(test_file_path, 'w') as f:
        f.write("Test write access")
    
    # Clean up test file
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
        print(f"Directory {DOCS_DIR} is writable")
except Exception as e:
    print(f"ERROR creating document directory {DOCS_DIR}: {str(e)}")
    # Fallback to a default directory in case of permission issues
    fallback_dir = os.path.join(os.getcwd(), "documents")
    try:
        os.makedirs(fallback_dir, exist_ok=True)
        print(f"Using fallback document directory: {fallback_dir}")
        DOCS_DIR = fallback_dir
    except Exception as e2:
        print(f"CRITICAL ERROR: Failed to create fallback directory: {str(e2)}")

app = FastAPI()

# Include routers from other API modules
app.include_router(verification_router)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development, update in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store active WebSocket connections
active_connections: Dict[str, WebSocket] = {}

class StorageConfigRequest(BaseModel):
    directory: str

class DocumentDeleteRequest(BaseModel):
    filename: str

class ValidationResultRequest(BaseModel):
    client_id: str
    decision: str  # "accept", "partial_reject", or "complete_reject"
    reason: Optional[str] = None
    additional_info_needed: Optional[List[str]] = None
    verification_type: Optional[str] = None  # "general", "medical", or "both"

# Dictionary to keep track of active orchestrators by client_id
active_orchestrators: Dict[str, Orchestrator] = {}

@app.post("/api/config/storage")
async def configure_storage(config: StorageConfigRequest):
    """Configure document storage directory"""
    global DOCS_DIR
    
    try:
        # Validate directory path
        if not config.directory:
            return {"error": "Directory path cannot be empty"}
        
        # Make path absolute if it's not already
        dir_path = config.directory
        if not os.path.isabs(dir_path):
            dir_path = os.path.abspath(dir_path)
            print(f"Converting to absolute path: {dir_path}")
        
        # Create directory if it doesn't exist
        try:
            os.makedirs(dir_path, exist_ok=True)
            print(f"Successfully created/confirmed directory: {dir_path}")
            
            # Test if directory is writable
            test_file_path = os.path.join(dir_path, ".test_write")
            with open(test_file_path, 'w') as f:
                f.write("Test write access")
            
            # Clean up test file
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
                print(f"Directory {dir_path} is writable")
            
            # Update global variable
            DOCS_DIR = dir_path
            
            return {
                "message": f"Storage directory updated to: {DOCS_DIR}",
                "directory": DOCS_DIR
            }
        except Exception as e:
            error_msg = f"Failed to create or write to directory {dir_path}: {str(e)}"
            print(f"ERROR: {error_msg}")
            return {"error": error_msg}
    except Exception as e:
        error_msg = f"Error configuring storage directory: {str(e)}"
        print(f"ERROR: {error_msg}")
        return {"error": error_msg}

@app.get("/api/config/storage")
async def get_storage_config():
    """Get current document storage configuration"""
    return {
        "directory": DOCS_DIR
    }

@app.get("/api/config/storage/status")
async def get_storage_status():
    """Get detailed status of the document storage directory"""
    try:
        directory_info = {
            "directory": DOCS_DIR,
            "exists": os.path.exists(DOCS_DIR),
            "is_directory": os.path.isdir(DOCS_DIR) if os.path.exists(DOCS_DIR) else False,
            "is_writable": False,
            "document_count": 0,
            "total_size": 0,
            "error": None
        }
        
        if not directory_info["exists"]:
            directory_info["error"] = f"Directory does not exist: {DOCS_DIR}"
            return directory_info
        
        if not directory_info["is_directory"]:
            directory_info["error"] = f"Path exists but is not a directory: {DOCS_DIR}"
            return directory_info
        
        # Check write permission by attempting to create a test file
        test_file_path = os.path.join(DOCS_DIR, ".test_write")
        try:
            with open(test_file_path, 'w') as f:
                f.write("Test write access")
            
            # Clean up test file
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
                directory_info["is_writable"] = True
        except Exception as e:
            directory_info["error"] = f"Directory is not writable: {str(e)}"
        
        # Count documents and calculate total size
        if os.path.exists(DOCS_DIR) and os.path.isdir(DOCS_DIR):
            try:
                files = []
                total_size = 0
                for filename in os.listdir(DOCS_DIR):
                    file_path = os.path.join(DOCS_DIR, filename)
                    if os.path.isfile(file_path):
                        # Skip hidden files like .test_write
                        if not filename.startswith('.'):
                            file_size = os.path.getsize(file_path)
                            total_size += file_size
                            files.append(filename)
                
                directory_info["document_count"] = len(files)
                directory_info["total_size"] = total_size
                directory_info["readable"] = True
            except Exception as e:
                directory_info["error"] = f"Failed to read directory contents: {str(e)}"
                directory_info["readable"] = False
        
        return directory_info
    except Exception as e:
        return {
            "directory": DOCS_DIR,
            "exists": False,
            "is_directory": False,
            "is_writable": False,
            "document_count": 0,
            "total_size": 0,
            "error": f"Error checking directory status: {str(e)}"
        }

@app.websocket("/ws")
async def websocket_endpoint_no_id(websocket: WebSocket):
    # For backward compatibility, generate a random client ID
    client_id = f"auto-{uuid.uuid4()}"
    await websocket.accept()
    
    try:
        # Store the connection
        active_connections[client_id] = websocket
        print(f"Client {client_id} connected (auto-generated). Total active connections: {len(active_connections)}")
        
        # Wait for document upload
        while True:
            data = await websocket.receive_text()
            data_json = json.loads(data)
            
            if data_json.get("type") == "document_upload":
                # Handle document upload
                file_data = data_json.get("data", {})
                filename = file_data.get("filename", "document.pdf")
                content_base64 = file_data.get("content", "")
                
                if not content_base64:
                    error_msg = "No file content provided"
                    print(f"ERROR: {error_msg}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
                    continue
                
                try:
                    # Create docs directory if it doesn't exist
                    os.makedirs(DOCS_DIR, exist_ok=True)
                    print(f"Confirmed document directory for WebSocket upload: {DOCS_DIR}")
                
                    # Save the document
                    file_path = os.path.join(DOCS_DIR, filename)
                    
                    try:
                        content = base64.b64decode(content_base64)
                        with open(file_path, "wb") as f:
                            f.write(content)
                        
                        # Verify file was written successfully
                        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                            print(f"Successfully saved WebSocket uploaded file: {file_path} ({os.path.getsize(file_path)} bytes)")
                
                        # Acknowledge successful upload
                        await websocket.send_text(json.dumps({
                            "type": "upload_success",
                            "data": {
                                "filename": filename,
                                "path": file_path,
                                "message": "Document uploaded successfully",
                                "size": os.path.getsize(file_path)
                            }
                        }))
                    except Exception as e:
                        error_msg = f"Failed to save file {filename}: {str(e)}"
                        print(f"ERROR: {error_msg}")
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "data": {
                                "message": error_msg
                            }
                        }))
                except Exception as e:
                    error_msg = f"Failed to create directory {DOCS_DIR}: {str(e)}"
                    print(f"ERROR: {error_msg}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
            
            elif data_json.get("type") == "verify_document":
                # Get the filename from the request
                filename = data_json.get("filename", "")
                # If filename is a list, join them as comma-separated for the task description
                if isinstance(filename, list):
                    file_list = filename
                    filename_str = ", ".join(file_list)
                    # Check that all files exist
                    missing_files = []
                    for fname in file_list:
                        file_path = os.path.join(DOCS_DIR, fname)
                        if not os.path.exists(file_path):
                            missing_files.append(fname)
                    
                    if missing_files:
                        error_msg = f"Files not found: {', '.join(missing_files)}"
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "data": {"message": error_msg}
                        }))
                        continue
                else:
                    file_list = [filename]
                    filename_str = filename
                    file_path = os.path.join(DOCS_DIR, filename)
                if not os.path.exists(file_path):
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": f"File {filename} not found"
                        }
                    }))
                    continue
                
                # Start the verification process
                try:
                    # Initialize the orchestrator
                    orchestrator = Orchestrator()
                    
                    # Store the orchestrator for validation callbacks
                    active_orchestrators[client_id] = orchestrator
                    
                    # Run the verification process in WebSocket mode
                    task = f"Verify and generate certificate for document(s): {filename_str}"
                    await orchestrator.run(task, websocket)
                    
                    # Clean up the orchestrator when done
                    if client_id in active_orchestrators:
                        del active_orchestrators[client_id]
                    
                except Exception as e:
                    # Clean up the orchestrator in case of error
                    if client_id in active_orchestrators:
                        del active_orchestrators[client_id]
                    
                    error_msg = f"Verification error: {str(e)}\n{traceback.format_exc()}"
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
    
    except WebSocketDisconnect:
        print(f"Client {client_id} disconnected")
        # Remove the connection
        if client_id in active_connections:
            del active_connections[client_id]
    except Exception as e:
        error_msg = f"WebSocket error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "data": {
                    "message": error_msg
                }
            }))
        except:
            pass
        finally:
            # Make sure to remove the connection in case of error
            if client_id in active_connections:
                del active_connections[client_id]

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    
    try:
        # Store the connection
        active_connections[client_id] = websocket
        print(f"Client {client_id} connected. Total active connections: {len(active_connections)}")
        
        # Wait for document upload
        while True:
            data = await websocket.receive_text()
            data_json = json.loads(data)
            
            if data_json.get("type") == "document_upload":
                # Handle document upload
                file_data = data_json.get("data", {})
                filename = file_data.get("filename", "document.pdf")
                content_base64 = file_data.get("content", "")
                
                if not content_base64:
                    error_msg = "No file content provided"
                    print(f"ERROR: {error_msg}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
                    continue
                
                try:
                    # Create docs directory if it doesn't exist
                    os.makedirs(DOCS_DIR, exist_ok=True)
                    print(f"Confirmed document directory for WebSocket upload: {DOCS_DIR}")
                    
                    # Save the document
                    file_path = os.path.join(DOCS_DIR, filename)
                    
                    try:
                        content = base64.b64decode(content_base64)
                        with open(file_path, "wb") as f:
                            f.write(content)
                        
                        # Verify file was written successfully
                        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                            print(f"Successfully saved WebSocket uploaded file: {file_path} ({os.path.getsize(file_path)} bytes)")
                            
                            # Acknowledge successful upload
                            await websocket.send_text(json.dumps({
                                "type": "upload_success",
                                "data": {
                                    "filename": filename,
                                    "path": file_path,
                                    "message": "Document uploaded successfully",
                                    "size": os.path.getsize(file_path)
                                }
                            }))
                        else:
                            error_msg = f"File was not properly saved: {file_path}"
                            print(f"ERROR: {error_msg}")
                            await websocket.send_text(json.dumps({
                                "type": "error",
                                "data": {
                                    "message": error_msg
                                }
                            }))
                    except Exception as e:
                        error_msg = f"Failed to save file {filename}: {str(e)}"
                        print(f"ERROR: {error_msg}")
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "data": {
                                "message": error_msg
                            }
                        }))
                except Exception as e:
                    error_msg = f"Failed to create directory {DOCS_DIR}: {str(e)}"
                    print(f"ERROR: {error_msg}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
            
            elif data_json.get("type") == "verify_document":
                # Get the filename from the request
                filename = data_json.get("filename", "")
                # If filename is a list, join them as comma-separated for the task description
                if isinstance(filename, list):
                    file_list = filename
                    filename_str = ", ".join(file_list)
                    # Check that all files exist
                    missing_files = []
                    for fname in file_list:
                        file_path = os.path.join(DOCS_DIR, fname)
                        if not os.path.exists(file_path):
                            missing_files.append(fname)
                    
                    if missing_files:
                        error_msg = f"Files not found: {', '.join(missing_files)}"
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "data": {"message": error_msg}
                        }))
                        continue
                else:
                    file_list = [filename]
                    filename_str = filename
                    file_path = os.path.join(DOCS_DIR, filename)
                    if not os.path.exists(file_path):
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "data": {
                                "message": f"File {filename} not found"
                            }
                        }))
                        continue
                
                # Start the verification process
                try:
                    # Initialize the orchestrator
                    orchestrator = Orchestrator()
                    
                    # Store the orchestrator for validation callbacks
                    active_orchestrators[client_id] = orchestrator
                    
                    # Run the verification process in WebSocket mode
                    task = f"Verify and generate certificate for document(s): {filename_str}"
                    await orchestrator.run(task, websocket)
                    
                    # Clean up the orchestrator when done
                    if client_id in active_orchestrators:
                        del active_orchestrators[client_id]
                    
                except Exception as e:
                    # Clean up the orchestrator in case of error
                    if client_id in active_orchestrators:
                        del active_orchestrators[client_id]
                    
                    error_msg = f"Verification error: {str(e)}\n{traceback.format_exc()}"
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "data": {
                            "message": error_msg
                        }
                    }))
    
    except WebSocketDisconnect:
        print(f"Client {client_id} disconnected")
        # Remove the connection
        if client_id in active_connections:
            del active_connections[client_id]
    except Exception as e:
        error_msg = f"WebSocket error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "data": {
                    "message": error_msg
                }
            }))
        except:
            pass
        finally:
            # Make sure to remove the connection in case of error
            if client_id in active_connections:
                del active_connections[client_id]

@app.get("/api/documents")
async def list_documents():
    """List all documents in the storage directory"""
    try:
        # Create docs directory if it doesn't exist
        os.makedirs(DOCS_DIR, exist_ok=True)
        
        # Get list of files
        files = []
        for filename in os.listdir(DOCS_DIR):
            file_path = os.path.join(DOCS_DIR, filename)
            if os.path.isfile(file_path):
                # Get file stats
                stats = os.stat(file_path)
                files.append({
                    "filename": filename,
                    "path": file_path,
                    "size": stats.st_size,
                    "last_modified": datetime.fromtimestamp(stats.st_mtime).isoformat()
                })
        
        return {"documents": files}
    except Exception as e:
        return {"error": str(e)}

@app.post("/api/connect")
async def connect(client_id: str = Form(...)):
    """Register a client ID for WebSocket communication"""
    return {"message": f"Client {client_id} registered successfully"}

@app.post("/api/upload")
async def upload_file(
    files: List[UploadFile] = File(...),
    client_id: Optional[str] = Form(None)
):
    """Upload documents and process them"""
    try:
        # Ensure docs directory exists
        try:
            os.makedirs(DOCS_DIR, exist_ok=True)
            print(f"Confirmed document upload directory: {DOCS_DIR}")
        except Exception as e:
            error_msg = f"Failed to create upload directory {DOCS_DIR}: {str(e)}"
            print(f"ERROR: {error_msg}")
            return {"error": error_msg}
        
        uploaded_files = []
        failed_files = []
        
        # Save each file
        for file in files:
            try:
                file_path = os.path.join(DOCS_DIR, file.filename)
                with open(file_path, "wb") as f:
                    shutil.copyfileobj(file.file, f)
                
                # Verify file was written
                if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                    print(f"Successfully saved file: {file_path} ({os.path.getsize(file_path)} bytes)")
                    uploaded_files.append({
                        "filename": file.filename,
                        "path": file_path,
                        "size": os.path.getsize(file_path)
                    })
                else:
                    error_msg = f"File was not properly saved: {file_path}"
                    print(f"ERROR: {error_msg}")
                    failed_files.append({
                        "filename": file.filename,
                        "error": error_msg
                    })
            except Exception as e:
                error_msg = f"Failed to save file {file.filename}: {str(e)}"
                print(f"ERROR: {error_msg}")
                failed_files.append({
                    "filename": file.filename,
                    "error": error_msg
                })
        
        # Check if any files were uploaded successfully
        if len(uploaded_files) == 0 and len(failed_files) > 0:
            return {
                "error": "All file uploads failed",
                "details": failed_files
            }
        
        # Return results including both successful and failed uploads
        result = {
            "message": f"{len(uploaded_files)} file(s) uploaded successfully" + 
                     (f", {len(failed_files)} file(s) failed" if failed_files else ""),
            "files": uploaded_files
        }
        
        if failed_files:
            result["failed_files"] = failed_files
        
        # Process the files asynchronously if client is connected
        if client_id and client_id in active_connections:
            # We don't start processing here - user will call verify_document
            pass
            
        return result
    except Exception as e:
        error_msg = f"Error processing upload: {str(e)}"
        print(f"ERROR: {error_msg}")
        return {"error": error_msg}

async def safe_send_message(client_id: str, message: Any) -> bool:
    """Safely send message through websocket with error handling"""
    try:
        if client_id in active_connections:
            websocket = active_connections[client_id]
            if websocket.client_state.CONNECTED:
                json_str = json.dumps(message, cls=DateTimeEncoder)
                await websocket.send_text(json_str)
                print(f"WebSocket message sent to {client_id}")
                return True
        return False
    except Exception as e:
        print(f"WebSocket send failed: {str(e)}")
        return False

async def process_document(data: Dict, client_id: Optional[str] = None):
    """Process the document and send updates via WebSocket"""
    try:
        # Initialize the orchestrator
        orchestrator = Orchestrator()
        
        # Get filename(s)
        if "filename" in data:
            filenames = data.get("filename")
            if not isinstance(filenames, list):
                filenames = [filenames]
        elif "filenames" in data:
            filenames = data.get("filenames")
        else:
            filenames = []
        
        # Get WebSocket connection if client_id is provided
        websocket = None
        if client_id:
            websocket = active_connections.get(client_id)
            if not websocket:
                print(f"No active WebSocket connection for client {client_id}")
                return
        
        # Run the verification process in WebSocket mode if websocket is available
        filename_str = ", ".join(filenames)
        task = f"Verify and generate certificate for document(s): {filename_str}"
        
        if websocket:
            await orchestrator.run(task, websocket)
        else:
            # Run in terminal mode
            result = await orchestrator.run(task)
            print(f"Document processed in terminal mode: {result}")
        
    except Exception as e:
        error_msg = f"Document processing error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        if client_id and client_id in active_connections:
            try:
                await active_connections[client_id].send_text(json.dumps({
                    "type": "error",
                    "data": {
                        "message": error_msg
                    }
                }))
            except:
                pass

@app.post("/api/validation/result")
async def submit_validation_result(result: ValidationResultRequest):
    """Submit validation result from frontend"""
    try:
        client_id = result.client_id
        
        # Check if orchestrator exists for this client
        if client_id not in active_orchestrators:
            return {
                "error": f"No active verification session found for client ID: {client_id}"
            }
        
        # Pass result to orchestrator
        orchestrator = active_orchestrators[client_id]
        if orchestrator.validation_pending:
            # Convert pydantic model to dict
            result_dict = result.dict()
            await orchestrator.receive_validation_result(result_dict)
            return {"message": "Validation result received successfully"}
        else:
            return {"error": "No validation request pending for this client"}
    except Exception as e:
        print(f"Error processing validation result: {str(e)}")
        traceback.print_exc()
        return {"error": f"Failed to process validation result: {str(e)}"}

@app.get("/api/certificates/download")
async def download_certificate(path: str):
    """Download a certificate file by its path"""
    try:
        # Handle Windows paths with backslashes
        path = path.replace('\\', '/')
        
        # Try to find the certificate if the full path isn't working
        if not os.path.exists(path):
            # Try to extract the filename only and search in the certificates directory
            filename = os.path.basename(path)
            certificates_dir = os.path.join(os.getcwd(), "certificates")
            alternate_path = os.path.join(certificates_dir, filename)
            
            if os.path.exists(alternate_path):
                path = alternate_path
            else:
                raise HTTPException(status_code=404, detail="Certificate file not found")
        
        # Security check - ensure the file is in the certificates directory or is a PNG file
        certificates_dir = os.path.join(os.getcwd(), "certificates")
        if not (os.path.abspath(path).startswith(os.path.abspath(certificates_dir)) or path.lower().endswith('.png')):
            raise HTTPException(status_code=403, detail="Access denied: File is outside the certificates directory")
        
        # Return the file as a downloadable response
        return FileResponse(
            path=path,
            media_type="image/png",
            filename=os.path.basename(path)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error downloading certificate: {str(e)}")

if __name__ == "__main__":
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True) 