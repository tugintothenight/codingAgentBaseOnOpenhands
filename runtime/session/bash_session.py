import os
import pty
import subprocess
import select
import time
import uuid

class BashSession:
    """
    Quản lý một phiên Bash liên tục.
    Sử dụng PTY để tương tác như một terminal thật.
    """

    def __init__(self, work_dir=None):
        self.work_dir = work_dir or os.getcwd()

        self.master_fd, self.slave_fd = pty.openpty()

        self.process = subprocess.Popen(
            ["/bin/bash", "--noediting", "-i"],
            stdin=self.slave_fd,
            stdout=self.slave_fd,
            stderr=self.slave_fd,
            cwd=self.work_dir,
            close_fds=True, 
            env=os.environ.copy()
        )
        
        os.close(self.slave_fd)
        os.set_blocking(self.master_fd, False)
        self._flush_initial_output()

    def _flush_initial_output(self, timeout=0.2):
        """Đọc và bỏ qua các output ban đầu khi khởi động shell"""
        time.sleep(timeout)
        try:
            while True:
                r, _, _ = select.select([self.master_fd], [], [], 0)
                if not r:
                    break
                os.read(self.master_fd, 10240)
        except OSError:
            pass

    def execute(self, command: str, timeout: int = 30) -> dict:
        """
        Gửi lệnh và chờ kết quả.
        """
        if self.process.poll() is not None:
            raise RuntimeError("Bash session process has died.")
        sentinel = f"END_SESSION_{uuid.uuid4().hex}"
        chained_cmd = f"{command}; echo 'EXIT_CODE:$?'; echo '{sentinel}'\n"
        os.write(self.master_fd, chained_cmd.encode('utf-8'))

        output_buffer = []
        start_time = time.time()
        exit_code = -1
        
        while True:
            if time.time() - start_time > timeout:
                return {
                    "output": "".join(output_buffer) + "\n[ERROR: Timeout]",
                    "exit_code": 124
                }

            r, _, _ = select.select([self.master_fd], [], [], 0.1)
            
            if self.master_fd in r:
                try:
                    data = os.read(self.master_fd, 4096)
                    if not data:
                        break

                    chunk = data.decode('utf-8', errors='replace')
                    output_buffer.append(chunk)
                    
                    combined_output = "".join(output_buffer)
                    if sentinel in combined_output:

                        raw_output, metadata = combined_output.split(f"EXIT_CODE:", 1)
                        code_str, _ = metadata.split(sentinel, 1)
                        exit_code = int(code_str.strip())

                        clean_output = self._clean_output(raw_output, command)
                        
                        return {
                            "output": clean_output.strip(),
                            "exit_code": exit_code
                        }

                except OSError:
                    break
        
        return {"output": "".join(output_buffer), "exit_code": -1}

    def _clean_output(self, raw_output, original_cmd):
        """
        Làm sạch output (PTY thường echo lại lệnh vừa gõ).
        """
        lines = raw_output.splitlines()
        if lines and original_cmd in lines[0]:
            lines.pop(0)
        return "\n".join(lines)

    def close(self):
        """Dọn dẹp tài nguyên"""
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait()
        os.close(self.master_fd)

if __name__ == "__main__":
    session = BashSession()
    print("Session started PID:", session.process.pid)

    print("\n--- Test 1: Simple Command ---")
    res = session.execute("echo 'Hello World'")
    print(f"Output: {res['output']}")
    print(f"Exit Code: {res['exit_code']}")

    print("\n--- Test 2: State Persistence (Variables) ---")
    session.execute("export MY_VAR='OpenHands Clone'")
    res = session.execute("echo $MY_VAR")
    print(f"Output: {res['output']}")  # Phải in ra 'OpenHands Clone'

    print("\n--- Test 3: State Persistence (Directory) ---")
    session.execute("mkdir -p /tmp/test_agent")
    session.execute("cd /tmp/test_agent")
    res = session.execute("pwd")
    print(f"Output: {res['output']}")  # Phải in ra '/tmp/test_agent'

    print("\n--- Test 4: Error Handling ---")
    res = session.execute("ls /non_existent_folder")
    print(f"Output: {res['output']}")
    print(f"Exit Code: {res['exit_code']}") # Phải khác 0

    session.close()