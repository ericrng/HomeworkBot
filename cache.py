import time
from dataclasses import dataclass

@dataclass
class Cache:
    data: dict
    timestamp: dict
    ttl: int
    max_size: int

    def remove_expired_data(self):
        expired_keys = list()
        for key in self.data.keys():
            if time.time() - self.timestamp[key] >= self.ttl:
                expired_keys.append(key)
        for key in expired_keys:
            del self.data[key], self.timestamp[key]

    def delete(self, key):
        if key in self.data:
            del self.data[key]
            del self.timestamp[key]

    def add(self, key, value):
        if len(self.data) == self.max_size:
            self.data.pop(next(iter(self.data.keys())))
            self.timestamp.pop(next(iter(self.timestamp.keys())))
        self.data[key] = value
        self.timestamp[key] = time.time()


    def get(self, key):
        if key in self.data:
            if time.time() - self.timestamp[key] >= self.ttl:
                self.data.pop(key)
                self.timestamp.pop(key)
                return None
            else:
                return self.data[key]
        else:
            return None