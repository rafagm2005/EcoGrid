# src/bplus.py
from typing import List, Any, Tuple
import bisect
import json
import os


class BPlus:
    """B+ Tree simulada em memória usando páginas (folhas) e índice de primeira chave.

    - `pages` é uma lista de listas; cada página contém tuplas (key, value) ordenadas por key.
    - `index_keys` guarda a primeira chave de cada página para busca O(log n) da página.
    """
    def __init__(self, path: str = "bplus_store.json", page_size: int = 100):
        self.path = path
        self.page_size = page_size
        self.pages: List[List[Tuple[str, Any]]] = []
        self.index_keys: List[str] = []
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.pages = json.load(f)
            except Exception:
                self.pages = []
        if not self.pages:
            self.pages = [[]]
        self._rebuild_index()
        self._flush()

    def _rebuild_index(self):
        self.index_keys = [page[0][0] for page in self.pages if page]

    def _flush(self):
        # persist pages as JSON array of pages
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.pages, f)

    def _find_page_index(self, key: str) -> int:
        """Acha o índice da página que deve conter `key` usando binary search sobre index_keys."""
        if not self.index_keys:
            return 0
        i = bisect.bisect_right(self.index_keys, key) - 1
        if i < 0:
            return 0
        return i

    def insert(self, key: str, value: Any):
        # encontra a página
        pi = self._find_page_index(key)
        page = self.pages[pi]
        keys = [k for k, _ in page]
        i = bisect.bisect_left(keys, key)
        if i < len(page) and page[i][0] == key:
            # substituir
            page[i] = (key, value)
        else:
            page.insert(i, (key, value))
        # split se necessário
        if len(page) > self.page_size:
            mid = len(page) // 2
            new_page = page[mid:]
            self.pages[pi] = page[:mid]
            self.pages.insert(pi+1, new_page)
        self._rebuild_index()
        self._flush()

    def range_query(self, start_key: str, end_key: str):
        res: List[Tuple[str, Any]] = []
        # encontrar página de início
        pi = self._find_page_index(start_key)
        # varrer páginas até ultrapassar end_key
        for p in range(pi, len(self.pages)):
            page = self.pages[p]
            for k, v in page:
                if k < start_key:
                    continue
                if k > end_key:
                    return res
                res.append((k, v))
        return res

    def all(self):
        return [item for page in self.pages for item in page]

    def range_for_node(self, node_id: str, start_ts: int, end_ts: int):
        """Busca entradas para um nó dentro de intervalo de timestamps.

        As chaves são esperadas no formato `{timestamp:020d}_{node_id}`.
        """
        start_key = f"{start_ts:020d}_{node_id}"
        end_key = f"{end_ts:020d}_{node_id}~"  # tilde para garantir inclusão
        items = self.range_query(start_key, end_key)
        # filtrar por sufixo de node_id (por segurança)
        return [(k, v) for k, v in items if k.endswith(f"_{node_id}")]
