from crewai.tools import tool
from pathlib import Path
import subprocess


SANDBOX_DIR = Path(__file__).parents[3] / "sandbox"
SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

@tool("List Sandbox Files")
def list_sandbox_files() -> str:
    """
    List the filenames currently in the sandbox directory.

    Returns:
        A newline-separated list of filenames, or a message if the
        sandbox is empty.
    """
    names = sorted(p.name for p in SANDBOX_DIR.iterdir())
    return "\n".join(names) if names else "The sandbox is empty."


@tool("Read Sandbox File")
def read_sandbox_file(filename: str) -> str:
    """
    Read and return the text contents of a file in the sandbox directory.

    Args:
        filename: The name of the file to read (e.g. "solution.py").
    Returns:
        The file's contents, or a message if the file does not exist.
    """
    path = SANDBOX_DIR / filename
    if not path.is_file():
        return f"No such file in the sandbox: {filename}"
    return path.read_text()


@tool("Write Sandbox File")
def write_sandbox_file(filename: str, content: str) -> str:
    """
    Write text to a file in the sandbox directory, replacing any existing
    file with the same name.

    Args:
        filename: The name of the file to write (e.g. "solution.py").
        content: The text content to write.
    Returns:
        A confirmation message.
    """
    path = SANDBOX_DIR / filename
    path.write_text(content)
    return f"Wrote {len(content)} characters to {filename}."


@tool("Run Sandbox Python File")
def run_sandbox_python(filename: str) -> str:
    """
    Execute a Python file from the sandbox directory inside an ephemeral
    Docker container, with the sandbox mounted as the working directory,
    and return whatever the script printed to stdout.

    Args:
        filename: The name of the Python file to run (e.g. "solution.py").
    Returns:
        The text printed to stdout by the executed script.
    """
    # Run the Python script inside an isolated Docker container
    result = subprocess.run(
        [
            # 1. "docker run": Tell Docker to create and start a new container
            # 2. "--rm": Automatically delete the container when execution finishes (keeps system clean)
            "docker", "run", "--rm",

            # 3. "-v" (volume mount): Bind-mount the host's SANDBOX_DIR directory into the container at /workspace
            #    Any file created or modified in /workspace is saved to SANDBOX_DIR on the host
            "-v", f"{SANDBOX_DIR}:/workspace",

            # 4. "-w" (working directory): Set the container's active working directory to /workspace
            "-w", "/workspace",

            # 5. "python:3.13-slim": Official lightweight Python 3.13 base image to run inside the container
            "python:3.13-slim",

            # 6. "python", filename: The command to execute inside the container (e.g. "python solution.py")
            "python", filename,
        ],
        # Capture standard output (stdout) and standard error (stderr) instead of printing to the terminal
        capture_output=True,
        # Decode the captured stdout/stderr bytes into a Python string (str) using UTF-8
        text=True,
        # Maximum execution time in seconds; prevents infinite loops by raising TimeoutExpired if exceeded
        timeout=60,
    )
    return result.stdout

sandbox_tools = [list_sandbox_files, read_sandbox_file, write_sandbox_file, run_sandbox_python]


def _never_cache(*_args, **_kwargs) -> bool:
    return False


# Sandbox state changes between calls (files appear/change/run), so caching tool
# results would feed agents stale data. Opt out of CrewAI's default tool caching.
for _t in sandbox_tools:
    _t.cache_function = _never_cache
