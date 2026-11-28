import os
import platform
import shutil
import subprocess
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[2]


def get_model_directories() -> list[Path]:
    directories = []

    custom_directory = os.getenv("AFRITECHMIND_MODELS_DIR")
    if custom_directory:
        directories.append(Path(custom_directory).expanduser())

    directories.append(APP_ROOT / "ai_models")
    directories.append(Path.home() / ".afritechmind" / "models")

    unique_directories = []
    seen = set()

    for directory in directories:
        resolved = directory.resolve()

        if resolved not in seen:
            seen.add(resolved)
            unique_directories.append(resolved)

    return unique_directories


def discover_models() -> list[dict]:
    models = []

    for directory in get_model_directories():
        if not directory.is_dir():
            continue

        for model_file in directory.rglob("*.gguf"):
            if not model_file.is_file():
                continue

            models.append({
                "name": model_file.stem,
                "filename": model_file.name,
                "path": str(model_file.resolve()),
                "size_bytes": model_file.stat().st_size,
                "format": "GGUF",
            })

    return models


def find_executable(names: list[str]) -> str | None:
    for name in names:
        executable = shutil.which(name)

        if executable:
            return executable

    return None


def check_runtime(name: str, executable: str | None) -> dict:
    if not executable:
        return {
            "available": False,
            "executable": None,
            "version": None,
        }

    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )

        version = (
            result.stdout.strip()
            or result.stderr.strip()
            or "Installed; version unavailable"
        )

        return {
            "available": True,
            "executable": executable,
            "version": version[:300],
        }

    except (OSError, subprocess.TimeoutExpired) as error:
        return {
            "available": True,
            "executable": executable,
            "version": f"Could not read version: {error}",
        }


def detect_runtimes() -> dict:
    ollama_executable = find_executable(["ollama", "ollama.exe"])

    llama_server = find_executable([
        "llama-server",
        "llama-server.exe",
    ])

    llama_cli = find_executable([
        "llama-cli",
        "llama-cli.exe",
    ])

    return {
        "ollama": check_runtime("Ollama", ollama_executable),
        "llama_cpp_server": check_runtime("llama.cpp server", llama_server),
        "llama_cpp_cli": check_runtime("llama.cpp CLI", llama_cli),
    }


def get_system_info() -> dict:
    return {
        "operating_system": platform.system(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }


if __name__ == "__main__":
    print("AFRITECHMIND AI ENVIRONMENT")
    print("=" * 45)

    print("\nGGUF model search locations:")
    for directory in get_model_directories():
        print(f"- {directory}")

    print("\nDiscovered GGUF models:")
    models = discover_models()

    if not models:
        print("No GGUF models found.")
    else:
        for model in models:
            size_gb = model["size_bytes"] / (1024 ** 3)
            print(f"- {model['name']} ({size_gb:.2f} GB)")
            print(f"  {model['path']}")

    print("\nDetected AI runtimes:")
    for name, runtime in detect_runtimes().items():
        print(f"\n{name}:")
        print(f"  Available: {runtime['available']}")
        print(f"  Executable: {runtime['executable']}")
        print(f"  Version: {runtime['version']}")

    print("\nSystem information:")
    for key, value in get_system_info().items():
        print(f"{key}: {value}")
