from fastapi import FastAPI

app = FastAPI(title="BrightPath Booking API")


@app.get("/")
def home():
    return {"message": "Hello from the BrightPath Booking API"}