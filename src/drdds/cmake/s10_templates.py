"""Keep the token stream of complete EmPy string templates within one generator."""
from functools import lru_cache


def install(em):
    if getattr(em, '__version__', '') != '3.3.4':
        return
    # ROSIDL uses whole strings. Reuse the parsed tokens only inside this
    # generator process. Every token still runs with the current message
    # and local context. A partial scan never populates the lookup.
    streams = {}

    class MessageScanner(em.Scanner):
        def __init__(self, prefix, data=''):
            super().__init__(prefix, data)
            self.key = (prefix, data) if data else None
            self.sequence = []
            self.replay = iter(streams[self.key]) if self.key in streams else None
            self.scanning = False

        def feed(self, data):
            self.key = None
            self.replay = None
            return super().feed(data)

        def one(self):
            if self.key is None or self.scanning:
                return super().one()
            if self.replay is not None:
                token = next(self.replay, None)
                if token is None:
                    self.set('')
                return token
            self.scanning = True
            try:
                token = super().one()
            finally:
                self.scanning = False
            if token is None:
                streams[self.key] = tuple(self.sequence)
                self.key = None
            else:
                self.sequence.append(token)
            return token

    em.Scanner = MessageScanner
    return streams


def install_expressions(em):
    """Compile a repeated template expression once. Never memoize its value."""
    if getattr(em, '__version__', '') != '3.3.4' or getattr(em, '_exec', None) is not exec:
        return

    @lru_cache(maxsize=512)
    def prepare(source, mode):
        return compile(source, '<string>', mode, dont_inherit=True)

    def evaluate(source, globals_, locals_=None):
        if isinstance(source, str):
            source = prepare(source.lstrip(' \t'), 'eval')
        return eval(source, globals_, locals_)

    def execute(source, globals_, locals_=None):
        if isinstance(source, str):
            source = prepare(source, 'exec')
        exec(source, globals_, locals_)

    # Do not touch builtins. These names belong to the generator's private
    # copy of em. The original EmPy caller still supplies the environment.
    em.eval = evaluate
    em._exec = execute
    return prepare.cache_info
