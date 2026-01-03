# Building for Windows

To create a standalone `.exe` for Windows, follow these steps on a Windows machine.

## Prerequisites
1.  Python 3.10+ installed.
2.  Project source code downloaded.

## Steps

1.  **Open PowerShell** in the project directory.

2.  **Create/Activate Virtual Environment**:
    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate
    ```

3.  **Install Dependencies**:
    ```powershell
    pip install -r requirements.txt
    ```
    *Note: This will install the Windows versions of `torch`, `uvicorn`, etc.*

4.  **Build the EXE**:
    Now that `build_win.spec` is included in the project, simply run:

    ```powershell
    pyinstaller --clean build_win.spec
    ```

5.  **Run**:
    -   Go to `dist\YoutubeMediaProcessor\`.
    -   Run `YoutubeMediaProcessor.exe`.

## Troubleshooting
-   **FFmpeg**: The Windows app also expects `ffmpeg` to be available. You might want to copy `ffmpeg.exe` into the `dist/YoutubeMediaProcessor/` folder or ensure it's in the system PATH.
