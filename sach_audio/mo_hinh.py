# Chuẩn bị llama-server và tải mô hình dịch
import os, shutil, subprocess
from huggingface_hub import list_repo_files, hf_hub_download

# Dán link file llama-server trên GitHub Releases (để trống = lấy từ Drive hoặc tự build)
BIN = '/content/llama-server'
LUU = f'{GOC}/llama-server'
if LINK_LLAMA:
    import urllib.request
    urllib.request.urlretrieve(LINK_LLAMA, BIN)
elif os.path.exists(LUU):
    shutil.copy(LUU, BIN)
else:
    subprocess.run('git clone -q --depth 1 https://github.com/ggml-org/llama.cpp /content/llama.cpp', shell=True, check=True)
    subprocess.run('cmake -S /content/llama.cpp -B /content/llama.cpp/build -DGGML_CUDA=ON -DGGML_NATIVE=OFF -DBUILD_SHARED_LIBS=OFF -DLLAMA_CURL=OFF > /content/cmake.log', shell=True, check=True)
    subprocess.run('cmake --build /content/llama.cpp/build --config Release --target llama-server -j 2 > /content/build.log', shell=True, check=True)
    shutil.copy('/content/llama.cpp/build/bin/llama-server', BIN)
    shutil.copy(BIN, LUU)
os.chmod(BIN, 0o755)

REPO = 'tencent/Hy-MT2-7B-GGUF'
ds = [f for f in list_repo_files(REPO) if f.endswith('.gguf')]
chon = [f for f in ds if 'q4_k_m' in f.lower()]
assert chon, f'Không thấy bản Q4_K_M, hãy sửa bộ lọc. Các file: {ds}'
MODEL = hf_hub_download(REPO, chon[0])
print(MODEL)
