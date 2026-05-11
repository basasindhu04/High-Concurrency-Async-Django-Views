from fastapi import FastAPI, HTTPException
import asyncio

app = FastAPI()

@app.get("/api/data_source_one")
async def source_one():
    await asyncio.sleep(1) # Simulate a slow I/O operation
    return {"source": "one", "data": [1, 2, 3]}

@app.get("/api/data_source_two")
async def source_two(fail: bool = False):
    await asyncio.sleep(1)
    if fail:
        raise HTTPException(status_code=500, detail="Internal Server Error")
    return {"source": "two", "data": [4, 5, 6]}
