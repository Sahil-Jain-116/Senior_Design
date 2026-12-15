"""Run the preserved Fedora generator with local paths, without replacing the RFA."""

import runpy
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    namespace = runpy.run_path(str(root / "tools" / "generalize_rfa.py"))
    output = root / "generated" / "ECE_445_RFA_Heterogeneous_Multi_Robot_Testbed.docx"
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    function = namespace["main"]
    function.__globals__["SOURCE"] = (
        root / "source-documents" / "ECE_445_RFA_Scaled_Multi_Robot_Docking_Testbed.docx"
    )
    function.__globals__["OUTPUT"] = output
    function()


if __name__ == "__main__":
    main()
