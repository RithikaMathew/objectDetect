"""Load the frozen reporting helpers on cluster Python before starting evaluator."""
from pathlib import Path
import runpy
import sys
import types

root=Path.cwd()
round3=root/'reports/cyclescope_research/tire_contact/round3'
evaluator=round3/'gate_c/final_evaluator.py'
sys.path[:0]=[str(evaluator.parent),str(round3),str(round3.parent),
              str(round3.parent/'round2'),str(round3/'support')]
dependency=round3/'write_b0b.py'
original=dependency.read_text()
# Inference imports only avg_ci from this module. Its uncalled report generator
# uses post-3.10 f-string syntax. Load the exact original helper definitions.
prefix,separator,_=original.partition('\ndef main():')
if not separator:
    raise RuntimeError('Frozen reporting module structure changed')
helpers=types.ModuleType('write_b0b')
helpers.__file__=str(dependency)
sys.modules['write_b0b']=helpers
exec(compile(prefix,str(dependency),'exec'),helpers.__dict__)
if sys.argv[1:]==['--dependency-check']:
    import frozen_supplement
    print('Frozen inference dependencies imported')
else:
    sys.argv=[str(evaluator),*sys.argv[1:]]
    runpy.run_path(str(evaluator),run_name='__main__')
