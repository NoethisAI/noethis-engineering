"""Ordinary linear fit and chronological baseline comparison on invented numbers."""
import math
import statistics

def evaluate():
    # Fully invented deterministic sequence; intentionally simple trend.
    values = [10 + 0.6*i + ((i % 4)-1.5)*0.2 for i in range(32)]
    cutoff = 24
    train = values[:cutoff]
    x = list(range(cutoff))
    xm, ym = statistics.mean(x), statistics.mean(train)
    beta = math.fsum((a-xm)*(b-ym) for a,b in zip(x,train))/math.fsum((a-xm)**2 for a in x)
    alpha = ym-beta*xm
    test = values[cutoff:]
    baseline = [train[-1]]*len(test)
    predicted = [alpha+beta*i for i in range(cutoff,len(values))]
    def mae(p):
        return round(statistics.mean(abs(a-b) for a,b in zip(test,p)),6)
    return {"train_count":len(train),"test_count":len(test),
            "constant_last_train_mae":mae(baseline),"linear_trend_mae":mae(predicted),
            "unit":"invented units","data":"constructed deterministic trend; descriptive only"}

if __name__ == "__main__":
    import json
    print(json.dumps(evaluate(), indent=2))
