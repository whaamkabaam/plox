class Environment:
    def __init__(self, parent=None):
        self.values = {}
        self.parent = parent

    def define(self, name, value):
        self.values[name] = value

    def get(self, name):
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise RuntimeError(f"undefined variable '{name}'")

    def assign(self, name, value):
        if name in self.values:
            self.values[name] = value
            return
        if self.parent is not None:
            self.parent.assign(name, value)
            return
        raise RuntimeError(f"undefined variable '{name}'")

    def get_at(self, distance, name):
        return self._ancestor(distance).values[name]

    def assign_at(self, distance, name, value):
        self._ancestor(distance).values[name] = value

    def _ancestor(self, distance):
        env = self
        for _ in range(distance):
            env = env.parent
        return env
