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
    # Fetch 5 reports (async ORM)
    reports = await Report.objects.all().aall()
    reports = list(reports[:5])
    reports_data = [{"id": r.id, "title": r.title} for r in reports]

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
        db_task = Report.objects.all().aall()
        api_one_task = client.get("http://mock_api:8001/api/data_source_one")
        api_two_task = client.get("http://mock_api:8001/api/data_source_two")

        # Run concurrently
        db_results, resp1, resp2 = await asyncio.gather(
            db_task,
            api_one_task,
            api_two_task
        )

    reports_data = [{"id": r.id, "title": r.title} for r in list(db_results)[:5]]
    
    return JsonResponse({
        "reports": reports_data,
        "source_one_data": resp1.json(),
        "source_two_data": resp2.json(),
    })

# 4. Synchronous Error View
async def sync_error_view(request):
    # This will trigger SynchronousOnlyOperation
    reports = Report.objects.all()
    # Accessing the queryset in an async view without .aall() might not trigger it immediately 
    # until we iterate or do something that hits the DB.
    # Actually, calling .all() is fine, but iterating or count() is not.
    # The requirement says "attempt to execute a synchronous ORM query directly"
    count = reports.count() # This should trigger it
    
    return JsonResponse({"count": count})

# 5. Resilient Async View
async def resilient_async_view(request):
    async with httpx.AsyncClient() as client:
        db_task = Report.objects.all().aall()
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
        "reports": [{"id": r.id, "title": r.title} for r in list(db_results)[:5]] if not isinstance(db_results, Exception) else {"error": str(db_results)},
        "source_one_data": resp1.json() if not isinstance(resp1, Exception) else {"error": str(resp1)},
        "source_two_data": resp2.json() if not isinstance(resp2, Exception) and resp2.status_code == 200 else {"error": "Service unavailable"},
    }

    return JsonResponse(response_data)

def index_view(request):
    links = {
        "Benchmark Dashboard": "/",
        "1. Synchronous View (Baseline)": "/sync/",
        "2. Naive Async (Common Pitfall)": "/naive-async/",
        "3. True Async (High Performance)": "/true-async/",
        "4. Synchronous Error demonstration": "/sync-error/",
        "5. Resilient Async (Error Handling)": "/resilient-async/",
    }
    
    html = "<h1>Async Django Benchmark Dashboard</h1><ul>"
    for label, url in links.items():
        html += f'<li><a href="{url}">{label}</a></li>'
    html += "</ul>"
    html += "<p>Refer to benchmarking_report.md for performance analysis.</p>"
    
    from django.http import HttpResponse
    return HttpResponse(html)
