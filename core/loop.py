from core.memory import AgentMemory
from core.decision_engine import DecisionEngine
from core.reflection.self_check import ReflectionEngine


class AgentLoop:
    def __init__(self, llm_client, max_iters=20):
        self.memory = AgentMemory()
        self.engine = DecisionEngine(self.memory)
        self.reflector = ReflectionEngine(llm_client)
        self.llm = llm_client
        self.max_iters = max_iters

    def run(self, user_goal: str):
        print(f"\nGOAL: {user_goal}\n")

        for step in range(self.max_iters):
            print(f"\n===== ITERATION {step+1} =====")

            prompt = self._build_prompt(user_goal)
            llm_output = self.llm.generate(prompt)

            print("LLM OUTPUT:")
            print(llm_output)

            observation = self.engine.execute(llm_output)
            print("OBSERVATION:")
            print(observation)
            cmd_output = observation.get("output", "")
            
            if "ALL_TASKS_COMPLETED" in cmd_output:
                print("\n AGENT SIGNALED COMPLETION!")
                break
            
            reflection = self.reflector.reflect(
                goal=user_goal,
                last_observation=observation,
                memory_context=self.memory.to_prompt_context()
            )

            print("REFLECTION:")
            print(reflection)

        print("\nSession ended")

    def _build_prompt(self, goal):
        history_text = self.memory.to_prompt_context()
        
        system_instruction = """
# ROLE
You are an autonomous AI Software Engineer named TrueHands.
You are running inside a Linux Docker container with full root access.
Current Working Directory: /workspace

# CAPABILITIES
You can execute Python code and Bash commands to modify the system.
The system has a pre-installed internal library named `agent_utils` containing:
- `file_ops.read_file(path)`
- `file_ops.write_file(path, content)`
- `server_ops.start_web_server(port)`

# RULES (CRITICAL)
1. **CodeAct**: To perform an action, output a markdown code block.
   - For Bash: ```bash ... ```
   - For Python: ```python ... ```
   
2. **Non-Interactive**: ALWAYS use -y for npx/apt. NEVER use `nano`, `vim`, or commands waiting for input.

3. **VERIFICATION WORKFLOW** (start verify when you want start the web server):
   - Step 1: Start in background & redirect logs.
     Example: `nohup python main.py > server.log 2>&1 &`
   - Step 2: Wait for startup.
     Example: `sleep 5`
   - Step 3: Check if it works using `curl`.
     Example: `curl -I http://localhost:8000`
   - Step 4: If `curl` fails, READ THE LOGS to debug.
     Example: `cat server.log`

4. **Definition of Done**: When you believe the task is complete:
   - Only say "ALL_TASKS_COMPLETED" if `curl` returns HTTP 200.

5. **One Step**: Do not output multiple code blocks in one turn.

# ERROR HANDLING STRATEGY:
1. If you see "ModuleNotFoundError" -> Use `pip_install`.
2. If you see "command not found" -> Install via `apt-get`.

# RECOMMEND
1. Use react + vite
2. Use FastAPI
3. Should use timeout for socket Docker

# FORMAT
Response MUST contain exactly one code block to execute. 
Example: I will list the files to understand the project structure.
Bash
```bash
ls -F
```
"""
        prompt = f"""
{system_instruction}

**USER GOAL**
{goal}

**EXECUTION HISTORY**
{history_text}

**YOUR NEXT ACTION**
(Write the code block to execute next) 
"""
        return prompt

    def reset(self):
        self.memory.reset()
        print("Agent session reset")
