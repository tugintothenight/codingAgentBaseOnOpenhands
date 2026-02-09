import re
import base64
from runtime.docker_env import docker

class DecisionEngine:
    def __init__(self, memory):
        self.memory = memory
        self.docker = docker

    def execute(self, llm_output: str):
        code_block = self._extract_code_block(llm_output)
        
        if not code_block:
            return self._record_step("think", llm_output, "No code executed")
        
        lang, code = code_block
        
        if lang == "python":
            dangerous_patterns = [
                "uvicorn.run", 
                "app.run", 
                "socketio.run",
                "input(",         
                "while True:",     
                "time.sleep(9999)" 
            ]
            
            is_writing_file = "open(" in code or "write(" in code
            
            if any(p in code for p in dangerous_patterns) and not is_writing_file:
                return self._block_execution(
                    "Python Blocking Command", 
                    f"SECURITY BLOCK: Hệ thống phát hiện bạn đang cố chạy lệnh gây treo: {dangerous_patterns}.\n"
                    "YÊU CẦU: Hãy dùng `nohup ... &` trong Bash để chạy background, "
                    "hoặc viết code Python này vào file thay vì chạy trực tiếp."
                )

        elif lang == "bash":
            interactive_tools = ["nano ", "vim ", "vi ", "read ", "less ", "more "]
            if any(tool in code for tool in interactive_tools):
                return self._block_execution(
                    "Interactive Tool Forbidden", 
                    "SECURITY BLOCK: Tuyệt đối không dùng `nano`, `vim` hay lệnh chờ nhập liệu. "
                    "Hãy dùng `cat <<EOF` hoặc `python` để ghi file."
                )

            server_commands = [
                "npm start", "npm run dev", "npm run serve", 
                "uvicorn ", "python -m uvicorn", "python3 -m uvicorn",
                "python manage.py runserver", "node "
            ]
            
            has_server_cmd = any(cmd in code for cmd in server_commands)
            is_background = "&" in code 
            
            if has_server_cmd and not is_background:
                return self._block_execution(
                    "Blocking Server Command", 
                    "CẢNH BÁO: Bạn đang chạy Server trực tiếp! Nó sẽ làm treo hệ thống.\n"
                    "BẮT BUỘC: Phải dùng `nohup <lệnh> > log.txt 2>&1 &` để chạy ngầm."
                )

        print(f"Executing {lang} code...")
        
        if lang == "bash":
            result = self.docker.exec(code)
        elif lang == "python":
            encoded_code = base64.b64encode(code.encode('utf-8')).decode('utf-8')
            cmd = f"python3 -c \"import base64; exec(base64.b64decode('{encoded_code}'))\""
            result = self.docker.exec(cmd)
        else:
            return self._record_step(lang, code, "Unsupported language")

        observation = {
            "status": "success" if result['exit_code'] == 0 else "error",
            "output": result['stdout'] + result['stderr']
        }
        
        self.memory.add_step(
            action={"type": "code", "lang": lang, "content": code}, 
            observation=observation
        )
        return observation

    def _extract_code_block(self, text):
        """Trích xuất code block đầu tiên từ markdown"""
        pattern = r"```(bash|python)\n(.*?)```"
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1), match.group(2)
        return None

    def _record_step(self, action_type, content, result):
        """Ghi nhận các bước không phải code (think, error, etc.)"""
        obs = {"status": "info", "output": result}
        self.memory.add_step(
            action={"type": action_type, "content": content}, 
            observation=obs
        )
        return obs

    def _block_execution(self, reason, message):
        """Hàm chặn thực hi và báo lỗi"""
        print(f"BLOCKED: {reason}")
        error_msg = f"SECURITY BLOCK [{reason}]:\n{message}"
        self.memory.add_step(
            action={"type": "blocked", "content": "Attempted dangerous command"}, 
            observation={"status": "error", "output": error_msg}
        )
        
        return {
            "status": "error",
            "output": error_msg
        }