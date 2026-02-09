class ProcessMonitor:
    """
    Chuẩn hóa output từ docker.exec để agent dễ hiểu
    """

    @staticmethod
    def parse(result: dict):
        return {
            "success": result["exit_code"] == 0,
            "stdout": result["stdout"][:4000],  # tránh context quá dài
            "stderr": result["stderr"][:2000],
            "exit_code": result["exit_code"]
        }
