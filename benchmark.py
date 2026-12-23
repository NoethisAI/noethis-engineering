"""In-process dispatch benchmark, no HTTP/network or model."""
import json, platform, statistics, tempfile, time
from pathlib import Path
from example import init, seed, dispatch
from evaluation import evaluate

def measure(n=200):
    with tempfile.TemporaryDirectory(prefix="equipment-example-") as directory:
        path=Path(directory)/"example.sqlite"
        init(path)
        seed(path)
        route="/api/summary?asset=N-101"
        for _ in range(20):
            assert dispatch(path,"GET",route,"north")[0]==200
        times=[]
        for _ in range(n):
            start=time.perf_counter_ns()
            status, result=dispatch(path,"GET",route,"north")
            times.append((time.perf_counter_ns()-start)/1e6)
            assert status==200 and result["count"]==3
        return {"environment":{"os":platform.system(),"architecture":platform.machine(),"python":platform.python_version()},
                "path":"in-process dispatch, SQLite summary of three fictional rows, no HTTP or model",
                "warmups":20,"observations":n,"median_ms":round(statistics.median(times),4),
                "p95_nearest_rank_ms":round(sorted(times)[(95*n+99)//100-1],4),
                "max_ms":round(max(times),4),"evaluation":evaluate()}

if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
