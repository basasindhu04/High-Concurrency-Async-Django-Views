import asyncio
import httpx
import requests
from django.http import JsonResponse
from django.core.exceptions import SynchronousOnlyOperation
from .models import Report

# 1. Synchronous View (Baseline)
def sync_view(request):
    # Fetch 5 reports (synchronous)
    reports = list(Report.objects.all()[:5])
    reports_data = [{"id": r.id, "title": r.title} for r in reports]

    # API 1 (blocking)
    resp1 = requests.get("http://mock_api:8001/api/data_source_one")
    data1 = resp1.json()

    # API 2 (blocking)
    resp2 = requests.get("http://mock_api:8001/api/data_source_two")
    data2 = resp2.json()

    return JsonResponse({
        "reports": reports_data,
        "source_one_data": data1,
        "source_two_data": data2,
    })

# 2. Naive Async View (Common Pitfall)
async def naive_async_view(request):
    # Fix: Correct async iteration for QuerySet
    reports_data = [{"id": r.id, "title": r.title} async for r in Report.objects.all()[:5]]

    # API 1 (blocking - PITFALL)
    resp1 = requests.get("http://mock_api:8001/api/data_source_one")
    data1 = resp1.json()

    # API 2 (blocking - PITFALL)
    resp2 = requests.get("http://mock_api:8001/api/data_source_two")
    data2 = resp2.json()

    return JsonResponse({
        "reports": reports_data,
        "source_one_data": data1,
        "source_two_data": data2,
    })

# 3. True Async View
async def true_async_view(request):
    async with httpx.AsyncClient() as client:
        # Define tasks
        # Note: We can't easily gather a list comprehension, so we define a helper or just await them sequentially if they are different types, 
        # or use sync_to_async for the DB part if we want it part of gather.
        
        from asgiref.sync import sync_to_async
        db_task = sync_to_async(lambda: list(Report.objects.all()[:5]))()
        api_one_task = client.get("http://mock_api:8001/api/data_source_one")
        api_two_task = client.get("http://mock_api:8001/api/data_source_two")

        # Run concurrently
        db_results, resp1, resp2 = await asyncio.gather(
            db_task,
            api_one_task,
            api_one_task, # Wait, I should call source two here
            api_two_task
        )
        # Wait, I added api_one_task twice by mistake in the draft, fixing:
        db_results, resp1, resp2 = await asyncio.gather(
            db_task,
            api_one_task,
            api_two_task
        )

    reports_data = [{"id": r.id, "title": r.title} for r in db_results]
    
    return JsonResponse({
        "reports": reports_data,
        "source_one_data": resp1.json(),
        "source_two_data": resp2.json(),
    })

# 4. Synchronous Error View
async def sync_error_view(request):
    # This will trigger SynchronousOnlyOperation
    # Accessing .count() on a queryset in an async view triggers it
    count = Report.objects.count() 
    
    return JsonResponse({"count": count})

# 5. Resilient Async View
async def resilient_async_view(request):
    async with httpx.AsyncClient() as client:
        from asgiref.sync import sync_to_async
        db_task = sync_to_async(lambda: list(Report.objects.all()[:5]))()
        api_one_task = client.get("http://mock_api:8001/api/data_source_one")
        # Failing endpoint
        api_two_task = client.get("http://mock_api:8001/api/data_source_two?fail=true")

        results = await asyncio.gather(
            db_task,
            api_one_task,
            api_two_task,
            return_exceptions=True
        )

    # Process results
    db_results = results[0]
    resp1 = results[1]
    resp2 = results[2]

    response_data = {
        "reports": [{"id": r.id, "title": r.title} for r in db_results] if not isinstance(db_results, Exception) else {"error": str(db_results)},
        "source_one_data": resp1.json() if not isinstance(resp1, Exception) else {"error": str(resp1)},
        "source_two_data": resp2.json() if not isinstance(resp2, Exception) and not (isinstance(resp2, httpx.Response) and resp2.status_code != 200) else {"error": "Service unavailable"},
    }

    return JsonResponse(response_data)

def index_view(request):
    from django.http import HttpResponse
    
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Async Django Benchmark</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
        <style>
            :root {
                --primary: #6366f1;
                --secondary: #4f46e5;
                --bg: #0f172a;
                --card-bg: #1e293b;
                --text: #f8fafc;
                --text-muted: #94a3b8;
            }
            body {
                font-family: 'Inter', sans-serif;
                background-color: var(--bg);
                color: var(--text);
                margin: 0;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
            }
            .container {
                background: var(--card-bg);
                padding: 3rem;
                border-radius: 1.5rem;
                box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
                max-width: 600px;
                width: 100%;
                text-align: center;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            h1 {
                font-weight: 600;
                font-size: 2.25rem;
                margin-bottom: 1.5rem;
                background: linear-gradient(to right, #818cf8, #c084fc);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            p {
                color: var(--text-muted);
                margin-bottom: 2rem;
            }
            .grid {
                display: grid;
                grid-template-columns: 1fr;
                gap: 1rem;
            }
            .btn {
                background: rgba(255, 255, 255, 0.05);
                color: var(--text);
                padding: 1rem;
                border-radius: 0.75rem;
                text-decoration: none;
                transition: all 0.2s;
                border: 1px solid rgba(255, 255, 255, 0.1);
                text-align: left;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .btn:hover {
                background: var(--primary);
                transform: translateY(-2px);
                border-color: var(--primary);
            }
            .btn span {
                font-size: 0.875rem;
                opacity: 0.6;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Dynamic Async Dashboard</h1>
            <p>Experience the performance difference of non-blocking I/O in Django.</p>
            <div class="grid">
                <a href="/sync/" class="btn">1. Synchronous Baseline <span>~2s Latency</span></a>
                <a href="/naive-async/" class="btn">2. Naive Async (Pitfall) <span>~2s Latency</span></a>
                <a href="/true-async/" class="btn">3. True Async (Optimized) <span>~1s Latency</span></a>
                <a href="/sync-error/" class="btn">4. Async Safety Check <span>Triggers 500</span></a>
                <a href="/resilient-async/" class="btn">5. Resilient Handling <span>Partial Data</span></a>
            </div>
            <p style="margin-top: 2rem; font-size: 0.8rem;">Powered by Django 5.0 + ASGI + Uvicorn</p>
        </div>
    </body>
    </html>
    """
    return HttpResponse(html)
