"""Eventos: fila FIFO para eventos comuns e heap para eventos críticos.

Mantemos compatibilidade com construtores antigos que usam `priority=`.
"""
from dataclasses import dataclass, field
import heapq
from collections import deque
from typing import Any, Optional
import time


@dataclass
class Event:
	# legacy-compatible field `priority` is aceito e mapeado para `level` se fornecido.
	priority: Optional[int] = None
	level: Optional[int] = None
	time: float = field(default_factory=time.time)
	type: str = ''
	node: Optional[str] = None
	payload: Any = None

	def __post_init__(self):
		# garantir que `level` esteja definido (menor = mais crítico)
		if self.level is None and self.priority is not None:
			self.level = self.priority
		if self.level is None:
			# default de criticidade baixa
			self.level = 5
		# extrair node do payload se estiver presente e node não definido
		if self.node is None and isinstance(self.payload, dict) and 'node' in self.payload:
			self.node = self.payload.get('node')


class EventQueue:
	"""Fila de eventos com duas estruturas:
	- `_heap` para eventos críticos (min-heap por `level`)
	- `_fifo` para eventos comuns (FIFO)

	`push` decide automaticamente onde inserir baseado em `ev.level`.
	"""
	def __init__(self):
		self._heap = []  # list of (level, counter, Event)
		self._fifo = deque()
		self._counter = 0

	def push_heap(self, ev: Event):
		heapq.heappush(self._heap, (ev.level, self._counter, ev))
		self._counter += 1

	def push_fifo(self, ev: Event):
		self._fifo.append(ev)

	def push(self, ev: Event):
		# critério: níveis baixos (<=1) são críticos e vão para o heap; outros para FIFO
		try:
			lvl = int(ev.level)
		except Exception:
			lvl = 5
		if lvl <= 1:
			self.push_heap(ev)
		else:
			self.push_fifo(ev)

	def pop(self) -> Optional[Event]:
		# processar primeiro heap (eventos críticos), depois FIFO
		if self._heap:
			return heapq.heappop(self._heap)[2]
		if self._fifo:
			return self._fifo.popleft()
		return None

	def is_empty(self) -> bool:
		return not self._heap and not self._fifo

	def __len__(self) -> int:
		return len(self._heap) + len(self._fifo)


