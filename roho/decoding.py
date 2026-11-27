"""Finite-language decoding for a closed-set classifier; no output repair.

Only token sequences for the declared complete JSON objects are permitted. The
model still selects the label; syntactic membership says nothing about correctness.
"""


class FiniteChoices:
    def __init__(self, sequences, eos_token_id):
        if type(eos_token_id) is not int or eos_token_id < 0:
            raise ValueError("A nonnegative EOS token ID is required")
        sequences = [tuple(sequence) for sequence in sequences]
        if not sequences or any(not sequence for sequence in sequences):
            raise ValueError("Choices must be nonempty token sequences")
        if len(set(sequences)) != len(sequences):
            raise ValueError("Duplicate token sequence")
        self.eos_token_id = eos_token_id
        self.next_tokens = {}
        for sequence in sequences:
            if any(type(token) is not int or token < 0 or token == eos_token_id for token in sequence):
                raise ValueError("Invalid token or embedded EOS in choice")
            complete = sequence + (eos_token_id,)
            for end, token in enumerate(complete):
                self.next_tokens.setdefault(complete[:end], set()).add(token)
        self.max_new_tokens = max(map(len, sequences)) + 1

    def allowed(self, generated):
        prefix = tuple(generated)
        if prefix not in self.next_tokens:
            raise ValueError("Generated prefix is outside the frozen choice language")
        return sorted(self.next_tokens[prefix])
