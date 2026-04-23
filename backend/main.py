from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import supervisors, runs

app = FastAPI(title="Order Supervisor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(supervisors.router, prefix="/api")
app.include_router(runs.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
