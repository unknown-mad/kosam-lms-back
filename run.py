"""Run Kosam LMS backend on port 8095."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8095,
        reload=True,
    )
