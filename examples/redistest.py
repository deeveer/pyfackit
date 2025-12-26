from pyfackit.stores.redis_store import RedisStore
import time

s = RedisStore(url="redis://localhost:6379/0")

s.set("hello", "world", ttl=3)
print("GET1 =", s.get("hello"))  # 應為 world

print("INCR1 =", s.incr("count"))  # 1
print("INCR2 =", s.incr("count"))  # 2

time.sleep(4)
print("GET2 =", s.get("hello"))  # None (因為 ttl=3)
