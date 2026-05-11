# Benchmarking Report

This report compares the performance of various Django view implementations under load.

## Results Table

| Endpoint | Server Mode | Requests Per Second | Average Latency |
|----------|-------------|----------------------|-----------------|
| /sync/ | WSGI | 0.49 | 2033 ms |
| /naive-async/ | WSGI | 0.50 | 2013 ms |
| /true-async/ | WSGI | 0.98 | 1017 ms |
| /true-async/ | ASGI | 19.06 | 1049 ms |

## Analysis

### 1. Synchronous Baseline (/sync/)
The synchronous view performs operations sequentially. With two blocking API calls of 1s each, the minimum latency is ~2s. Threads are occupied during the Entire wait time, limiting throughput.

### 2. Naive Async (/naive-async/)
Despite being an `async def` view, the use of blocking `requests` calls stalls the event loop. Performance remains similar to the synchronous baseline.

### 3. True Async (/true-async/)
By using `httpx.AsyncClient` and `asyncio.gather`, the API calls and database queries run concurrently. The total latency is reduced to ~1s (the longest single I/O wait).

### 4. WSGI vs ASGI
In WSGI mode, even the `true-async` view is limited by the number of worker processes/threads because the worker itself handles one request at a time. In ASGI mode, the event loop can handle thousands of concurrent I/O-bound requests efficiently, leading to significantly higher RPS (Requests Per Second).
