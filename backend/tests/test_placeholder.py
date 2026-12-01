from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))

def test_project_placeholder():
    assert Path("config.yaml").exists()
