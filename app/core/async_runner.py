import asyncio

loop = asyncio.new_event_loop()

def run_asyncio(coro, timeout: float | None = None):
    return loop.run_until_complete(
        asyncio.wait_for(coro, timeout=timeout)
    )

def close_asyncio():
    loop.close()