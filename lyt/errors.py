# LYT 解释器统一错误类型
class LytError(Exception):
    def __init__(self, message, line=None, kind="运行时错误"):
        super().__init__(message)
        self.message = message
        self.line = line
        self.kind = kind

    def format(self):
        loc = f"第 {self.line} 行：" if self.line is not None else ""
        return f"[LYT {self.kind}] {loc}{self.message}"
