class ReflectionEngine:
    def __init__(self, llm_client):
        self.llm = llm_client

    def reflect(self, goal: str, last_observation: dict, memory_context: str):
        prompt = f"""
You are a senior code reviewer analyzing the agent's last action.

GOAL: {goal}
LAST OBSERVATION: {last_observation}
MEMORY SO FAR: {memory_context}

INSTRUCTIONS:
- Review the LAST OBSERVATION carefully.
- If there is an error (Traceback, command not found, 404, etc.), output "fix_error" and suggest a fix.
- If the action succeeded, output "continue".
- DO NOT say "done". The agent decides when to finish using a special command.

Answer in JSON:
{{
  "status": "continue" | "fix_error",
  "reason": "short explanation"
}}
"""

        output = self.llm.generate(prompt)

        try:
            import json
            print("output reflection: ", output)
            return json.loads(output)
        except json.JSONDecodeError:
            start = output.find("{")
            end = output.rfind("}")
            if start != -1 and end != -1:
                try:
                    return json.loads(output[start:end+1])
                except:
                    return {"status": "continue", "reason": "reflection parse failed"}
            return {"status": "continue", "reason": "reflection parse failed"}
