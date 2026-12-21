import asyncio

loop = asyncio.new_event_loop()

def run_asyncio(coro):
    return loop.run_until_complete(coro)

def close_asyncio():
    loop.close()