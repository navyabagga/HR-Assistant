import os
import pickle
import numpy as np
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.embeddings import Embeddings
from sklearn.feature_extraction.text import TfidfVectorizer
from dotenv import load_dotenv

load_dotenv()

FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "data/faiss_index")
POLICY_DOCUMENT_PATH = os.getenv("POLICY_DOCUMENT_PATH", "data/HR-Policy-Manual.pdf")
TFIDF_MODEL_PATH = os.path.join(FAISS_INDEX_PATH, "tfidf.pkl")

_embeddings = None
_vectorstore = None


class TFIDFEmbeddings(Embeddings):
    """Offline TF-IDF embeddings — no internet or model download required."""

    def __init__(self, vectorizer: TfidfVectorizer = None):
        self.vectorizer = vectorizer or TfidfVectorizer(
            max_features=1536, sublinear_tf=True, ngram_range=(1, 2)
        )
        self._fitted = vectorizer is not None

    def fit(self, texts: list[str]):
        self.vectorizer.fit(texts)
        self._fitted = True

    def _embed(self, text: str) -> list[float]:
        vec = self.vectorizer.transform([text]).toarray()[0]
        norm = np.linalg.norm(vec)
        return (vec / norm if norm > 0 else vec).tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not self._fitted:
            self.fit(texts)
        matrix = self.vectorizer.transform(texts).toarray()
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1
        return (matrix / norms).tolist()

    def embed_query(self, text: str) -> list[float]:
        if not self._fitted:
            raise RuntimeError("TFIDFEmbeddings must be fitted before querying.")
        return self._embed(text)

    def save(self, path: str):
        with open(path, "wb") as f:
            pickle.dump(self.vectorizer, f)

    @classmethod
    def load(cls, path: str) -> "TFIDFEmbeddings":
        with open(path, "rb") as f:
            vectorizer = pickle.load(f)
        return cls(vectorizer=vectorizer)


def get_embeddings() -> TFIDFEmbeddings:
    global _embeddings
    if _embeddings is not None:
        return _embeddings
    if os.path.exists(TFIDF_MODEL_PATH):
        _embeddings = TFIDFEmbeddings.load(TFIDF_MODEL_PATH)
    else:
        _embeddings = TFIDFEmbeddings()
    return _embeddings


def build_index(doc_path: str = POLICY_DOCUMENT_PATH) -> FAISS:
    loader = PyPDFLoader(doc_path)
    pages = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(pages)
    texts = [c.page_content for c in chunks]

    embeddings = TFIDFEmbeddings()
    embeddings.fit(texts)

    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    embeddings.save(TFIDF_MODEL_PATH)

    global _embeddings
    _embeddings = embeddings

    vs = FAISS.from_documents(chunks, embeddings)
    vs.save_local(FAISS_INDEX_PATH)

    global _vectorstore
    _vectorstore = vs
    return vs


def load_index() -> FAISS:
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    embeddings = get_embeddings()
    if os.path.exists(os.path.join(FAISS_INDEX_PATH, "index.faiss")):
        _vectorstore = FAISS.load_local(
            FAISS_INDEX_PATH, embeddings, allow_dangerous_deserialization=True
        )
    else:
        _vectorstore = build_index()
    return _vectorstore


def reload_index():
    global _vectorstore, _embeddings
    _vectorstore = None
    _embeddings = None
    return build_index()


def similarity_search(query: str, k: int = 4) -> list:
    vs = load_index()
    return vs.similarity_search(query, k=k)
