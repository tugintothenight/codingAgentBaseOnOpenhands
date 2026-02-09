from core.loop import AgentLoop
from llm.llm_client import LLMClient
from runtime.docker_env import docker
from dotenv import load_dotenv
import os
import atexit

load_dotenv(override=True)
api_key = os.getenv("GEMINI_API_KEY")

def cleanup():
    docker.stop()

if __name__ == "__main__":
    # Đăng ký hàm dọn dẹp để tắt docker khi code dừng
    atexit.register(cleanup)

    docker.start()
    llm = LLMClient(api_key=api_key)
    agent = AgentLoop(llm)

    goal = "create a simple web play mario game using react and fastapi. Ensure the game has basic functionality where a player can control Mario to jump and avoid obstacles. Once completed, declare the task done."
    
    try:
        agent.run(goal)
        print("http://localhost:3000")
        input()
    except KeyboardInterrupt:
        print("\nUser stopped execution.")
    finally:
        docker.stop()