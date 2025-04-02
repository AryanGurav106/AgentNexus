from src.core.orchestrator import Orchestrator
import asyncio
import uvicorn
from src.api.main import app
import threading

def run_server():
    uvicorn.run(app, host="0.0.0.0", port=8000)

async def main():
    # Start the FastAPI server in a separate thread
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True  # This ensures the server thread will exit when the main program exits
    server_thread.start()
    
    # Wait a moment for the server to start
    await asyncio.sleep(1)
    
    # Run the orchestrator in terminal mode
    orchestrator = Orchestrator()
    await orchestrator.run()

if __name__ == "__main__":
    asyncio.run(main())