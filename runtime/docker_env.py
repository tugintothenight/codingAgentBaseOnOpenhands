import docker
import uuid
import tarfile
import io
import os

class DockerEnv:
    def __init__(self, image="python:3.11-slim", workdir="/workspace"):
        self.client = docker.from_env()
        self.image = image
        self.workdir = workdir
        self.container = None

    def start(self):
        name = f"openhandsfake-{uuid.uuid4().hex[:6]}"
        print(f"Starting Docker container: {name}...")
        self.container = self.client.containers.run(
            self.image,
            command="sleep infinity",
            tty=True,
            detach=True,
            working_dir=self.workdir,
            name=name,
            ports={'3000/tcp': 3000} 
        )
        
        print("Injected agent_utils into Docker.")
        local_tool_path = os.path.abspath("runtime/resources/agent_utils")
        remote_tool_path = "/workspace/agent_utils"
        
        self.inject_folder(local_tool_path, remote_tool_path)
        print("Injected agent_utils.")
        return self.container.id

    def inject_folder(self, local_path, remote_path):
        """ịnect folder to docker"""
        if not os.path.exists(local_path):
            print(f"Warning: Local tool path not found: {local_path}")
            return

        tar_stream = io.BytesIO()
        with tarfile.open(fileobj=tar_stream, mode='w') as tar:
            tar.add(local_path, arcname=os.path.basename(remote_path))
        
        tar_stream.seek(0)
        parent_dir = os.path.dirname(remote_path)
        self.container.exec_run(f"mkdir -p {parent_dir}")
        self.container.put_archive(
            path=parent_dir,
            data=tar_stream
        )

    def exec(self, cmd: str):
        if not self.container:
            raise RuntimeError("Container not started")
        wrapped_cmd = ["/bin/bash", "-c", cmd]
        print(f"Đang chạy lệnh: {wrapped_cmd}")
        exec_result = self.container.exec_run(
            wrapped_cmd,
            workdir=self.workdir,
            stdout=True,
            stderr=True,
            demux=True,
            environment={"PYTHONPATH": "/workspace"},
        )

        stdout, stderr = exec_result.output
        return {
            "exit_code": exec_result.exit_code,
            "stdout": stdout.decode() if stdout else "",
            "stderr": stderr.decode() if stderr else "",
        }

    def write_file(self, path: str, content: str):
        data = content.encode()
        tarstream = io.BytesIO()
        tar = tarfile.TarFile(fileobj=tarstream, mode="w")
        tarinfo = tarfile.TarInfo(name=path)
        tarinfo.size = len(data)
        tar.addfile(tarinfo, io.BytesIO(data))
        tar.close()
        tarstream.seek(0)

        self.container.put_archive(self.workdir, tarstream)

    def read_file(self, path: str):
        bits, _ = self.container.get_archive(f"{self.workdir}/{path}")
        file_like = io.BytesIO(b"".join(bits))
        tar = tarfile.open(fileobj=file_like)
        member = tar.getmembers()[0]
        return tar.extractfile(member).read().decode()

    def stop(self):
        if self.container:
            print("stop container")
            self.container.stop()
            self.container.remove()
            self.container = None

docker = DockerEnv()
