from datetime import datetime

class AgentMemory:
    def __init__(self, max_steps=50):
        self.history = []
        self.max_steps = max_steps

    def add_step(self, action: dict, observation: dict):
        step = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "observation": observation
        }
        self.history.append(step)

        if len(self.history) > self.max_steps:
            self.history.pop(0)

    def to_prompt_context(self):
        """
        Tạo context cho prompt nhưng có áp dụng tối ưu hoá giữ 2 bước đầu + 10 bước cuối.
        """
        selected_steps = []
        
        if len(self.history) <= 12:
            selected_steps = self.history
        else:
            selected_steps.extend(self.history[:2])
            selected_steps.append({
                "timestamp": "...",
                "action": "SYSTEM_NOTE",
                "observation": {"output": f"... [Skipped {len(self.history) - 12} intermediate steps to save memory] ..."}
            })
            selected_steps.extend(self.history[-10:])

        lines = []
        for step in selected_steps:
            action = step["action"]
            obs = step["observation"]

            lines.append(f"\n[STEP @ {step['timestamp']}]")
            if action == "SYSTEM_NOTE":
                lines.append(f"System: {obs['output']}")
                continue

            if isinstance(action, dict) and action.get("type") == "code":
                lang = action.get("lang", "bash")
                content = action.get("content", "").strip()
                code_lines = content.split('\n')
                if len(code_lines) > 20: 
                    content = "\n".join(code_lines[:5]) + "\n... [Code Snippet Truncated] ...\n" + "\n".join(code_lines[-5:])
                lines.append(f"Action:\n```{lang}\n{content}\n```")
            else:
                lines.append(f"Action: {action}")

            raw_output = obs.get("output") or obs.get("result") or obs.get("error") or ""
            if len(raw_output) > 1000:
                truncated_output = raw_output[:500] + f"\n... [Output truncated. Total length: {len(raw_output)}] ...\n" + raw_output[-500:]
            else:
                truncated_output = raw_output
            if obs.get("status") == "success":
                lines.append(f"Output:\n{truncated_output}")
            else:
                lines.append(f"Execution Error:\n{truncated_output}")

        return "\n".join(lines)

    def reset(self):
        self.history = []