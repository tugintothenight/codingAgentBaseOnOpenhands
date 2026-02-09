class OutputSummarizer:

    @staticmethod
    def summarize(text: str, max_lines: int = 50):
        lines = text.splitlines()
        if len(lines) <= max_lines:
            return text
        return "\n".join(lines[:max_lines]) + "\n... (truncated)"
