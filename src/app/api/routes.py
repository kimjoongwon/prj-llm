from fastapi import APIRouter

router = APIRouter()


@router.get("/example")
async def example_endpoint():
    """예제 API 엔드포인트"""
    return {"message": "This is an example endpoint"}


@router.post("/example")
async def create_example(data: dict):
    """예제 POST 엔드포인트"""
    return {"message": "Data received", "data": data}
