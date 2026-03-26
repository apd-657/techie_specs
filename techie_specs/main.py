# main.py
import threading
from core.pipeline   import TechieSpecsPipeline
from core.api_server import start_api

if __name__ == "__main__":
    pipeline = TechieSpecsPipeline()

    # Start FastAPI in background thread
    api_thread = threading.Thread(
        target=start_api, args=(pipeline,), daemon=True
    )
    api_thread.start()

    print("[Main] API running at http://localhost:8000")
    print("[Main] Starting real-time pipeline... Press Q to quit.")

    # Run the main pipeline (blocking)
    pipeline.run()