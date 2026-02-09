import os

def write_file(path, content):
    # Đảm bảo thư mục tồn tại
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Successfully wrote to {path}")

def read_file(path):
    if not os.path.exists(path):
        return f"Error: File {path} not found"
    with open(path, "r", encoding="utf-8") as f:
        return f.read()