"""Single-writer, sequential-run reservation accounting; not an API billing claim."""
import json
import os
import time
from pathlib import Path
from .backend import BudgetExceeded
from .common import canonical, digest


class ReservationLedger:
    def __init__(self, path, ceiling):
        self.path = Path(path)
        if type(ceiling) is not int or ceiling <= 0:
            raise ValueError("Invalid token ceiling")
        self.ceiling = ceiling
        self.events = []
        self.pending = {}
        self.completed_tokens = self.charged_tokens = 0
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                event = json.loads(line)
                if event.pop("hash") != digest(event) or event["previous"] != (self.events[-1]["hash"] if self.events else None):
                    raise ValueError("Reservation ledger integrity failure")
                event["hash"] = digest(event)
                self._consume(event)

    def _consume(self, event):
        if event["ceiling"] != self.ceiling:
            raise ValueError("Token ceiling changed")
        call = event["call"]
        if event["kind"] == "reserve":
            if call != sum(e["kind"] == "reserve" for e in self.events):
                raise ValueError("Nonsequential call identity")
            amount = event["input_tokens"] + event["max_new_tokens"]
            if amount <= 0 or self.charged_tokens + amount > self.ceiling:
                raise ValueError("Invalid reservation")
            self.pending[call] = event
            self.charged_tokens += amount
        elif event["kind"] == "complete":
            reservation = self.pending.pop(call)
            output = event["output_tokens"]
            if type(output) is not int or not 0 <= output <= reservation["max_new_tokens"]:
                raise ValueError("Invalid completed output length")
            self.charged_tokens -= reservation["max_new_tokens"] - output
            self.completed_tokens += reservation["input_tokens"] + output
        else:
            raise ValueError("Unknown ledger event")
        self.events.append(event)

    def append(self, data):
        event = {**data, "ceiling": self.ceiling,
                 "previous": self.events[-1]["hash"] if self.events else None}
        event["hash"] = digest(event)
        # This component requires one externally owned sequential writer.
        with self.path.open("a") as stream:
            stream.write(canonical(event) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        self._consume(event)
        return event

    def reserve(self, role, messages, input_tokens, maximum, seed, temperature, choices):
        if self.pending:
            raise RuntimeError("Unfinished call: actual cost unknown; no resume or retry")
        if type(input_tokens) is not int or input_tokens < 0 or type(maximum) is not int or maximum <= 0:
            raise ValueError("Invalid reservation lengths")
        if self.charged_tokens + input_tokens + maximum > self.ceiling:
            raise BudgetExceeded("Global conservative token ceiling reached")
        return self.append({"kind":"reserve", "call":sum(e["kind"] == "reserve" for e in self.events),
            "role":role, "input_tokens":input_tokens, "max_new_tokens":maximum,
            "messages":messages,"choices":choices,
            "request_sha256":digest({"messages":messages,"seed":seed,"temperature":temperature,"choices":choices}),
            "seed":seed, "temperature":temperature, "unix_time":time.time()})


class ReservedBackend:
    """Uses model.generate directly; the shared ledger replaces local call metering."""
    def __init__(self, backend, ledger, role):
        self.inner, self.ledger, self.role = backend, ledger, role
        self.kind = backend.kind
        self.encode = backend.encode

    def complete(self, messages, max_new_tokens, seed, temperature=0, choices=None):
        if choices is not None and (not choices or any(not isinstance(x,str) or not x for x in choices) or len(set(choices)) != len(choices)):
            raise ValueError("Invalid finite choices")
        count = self.inner.input_length(messages)
        if count + max_new_tokens > self.inner.max_context:
            # Infrastructure/configuration error, not a graded task failure.
            raise RuntimeError("Screen context ceiling exceeded")
        reservation = self.ledger.reserve(self.role,messages,count,max_new_tokens,seed,temperature,choices)
        start = time.monotonic()
        try:
            extra = {} if choices is None else {"choices":choices}
            text, output = self.inner.generate(messages,max_new_tokens,seed,temperature,**extra)
            if not isinstance(text,str) or type(output) is not int or not 0 <= output <= max_new_tokens:
                raise RuntimeError("Invalid backend result")
            elapsed = time.monotonic()-start
            event = self.ledger.append({"kind":"complete","call":reservation["call"],
                "output_tokens":output,"text":text,"text_sha256":digest(text),"seconds":elapsed,"unix_time":time.time()})
            if choices is not None and text not in choices:
                raise RuntimeError("Finite decoder invariant failed; completed cost retained")
        except Exception as exc:
            raise RuntimeError("Screen model call aborted; inspect retained reservation") from exc
        return text, {"input_tokens":count,"output_tokens":output,"seconds":elapsed,
                      "call":reservation["call"],"ledger_sha256":event["hash"],"backend":self.kind,"role":self.role}
