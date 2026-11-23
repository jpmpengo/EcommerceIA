import math
import ssl
import httpx
import truststore
from openai import OpenAI


class SupplierSemanticMatchingService:
    MODEL = "text-embedding-3-small"

    def __init__(self, client=None):
        if client is None:
            ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            http_client = httpx.Client(verify=ssl_context, timeout=120.0)
            client = OpenAI(http_client=http_client)
        self.client = client
        self.cache = {}
        self.api_calls = 0

    def embeddings_for(self, texts):
        texts = [str(text or "").strip()[:6000] for text in texts]
        missing = list(dict.fromkeys(text for text in texts if text and text not in self.cache))
        if missing:
            response = self.client.embeddings.create(model=self.MODEL, input=missing)
            vectors = sorted(response.data, key=lambda item: item.index)
            if len(vectors) != len(missing):
                raise ValueError("Nombre embeddings inattendu")
            self.cache.update({text: vector.embedding for text, vector in zip(missing, vectors)})
            self.api_calls += 1
        return [self.cache.get(text) for text in texts]

    @staticmethod
    def similarity(left, right):
        if not left or not right:
            return None
        dot = sum(a * b for a, b in zip(left, right))
        norm_left = math.sqrt(sum(a * a for a in left))
        norm_right = math.sqrt(sum(b * b for b in right))
        return dot / (norm_left * norm_right) if norm_left and norm_right else None

    def compare(self, reference, candidates):
        candidates = list(candidates)
        vectors = self.embeddings_for([reference, *candidates])
        return [self.similarity(vectors[0], vector) for vector in vectors[1:]]
