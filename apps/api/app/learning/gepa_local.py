import os
import subprocess
import sys
import json
from importlib.util import find_spec
from app.core.common import require, Problem
from app.core.config import cfg


def available():
    return cfg.ai_provider != "demo" and all(find_spec(name) is not None for name in ("dspy", "gepa"))


def propose(samples):
    env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "TMPDIR", "PYTHONPATH", "VIRTUAL_ENV"}}
    env.update(AI_PROVIDER=cfg.ai_provider, AI_BASE_URL=cfg.ai_base_url,
               AI_MODEL=cfg.ai_model, AI_LIGHT_MODEL=cfg.ai_light_model,
               AI_TIMEOUT_SECONDS=str(cfg.ai_timeout_seconds), AI_MAX_TOKENS=str(cfg.ai_max_tokens),
               AI_MAX_ITERATIONS=str(cfg.ai_max_iterations), NO_PROXY="*")
    try:
        proc = subprocess.run([sys.executable, "-m", "app.learning.gepa_local"],
                              input=json.dumps(samples), env=env, text=True, capture_output=True,
                              timeout=min(cfg.job_timeout_seconds, cfg.ai_timeout_seconds), check=True)
        return int(proc.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        raise Problem("Timeout GEPA", 408) from None
    except (subprocess.CalledProcessError, ValueError, IndexError):
        raise Problem("GEPA non disponibile o output non valido. Verifica optimizer e provider", 422) from None


def compile_rule(samples):
    require(cfg.ai_provider in ("local", "gpu"), "GEPA richiede un modello locale", 409)
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    os.environ["DSPY_DISABLE_CACHE"] = "1"
    try:
        import dspy
    except ImportError:
        raise Problem("Installa il gruppo optimizer", 409) from None
    lm = dspy.LM("openai/"+cfg.model, api_base=cfg.ai_base_url, api_key="local-only",
                  max_tokens=cfg.ai_max_tokens, timeout=cfg.ai_timeout_seconds, cache=False, num_retries=0)
    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        success = str(prediction.threshold) == str(example.threshold)
        return dspy.Prediction(score=float(success), feedback="Correct" if success else
                               f"Expected cutoff hour {example.threshold}. Return the integer only.")

    def example(batch):
        goal = max((x["hour"] for x in batch if x["loyal"] and x["expected"] == 0), default=0)
        return dspy.Example(cases=str(batch), threshold=str(goal)).with_inputs("cases")

    with dspy.context(lm=lm):
        program = dspy.Predict("cases -> threshold")
        program.signature = program.signature.with_instructions(
            "Return only the largest hour with zero fee for loyal guests, or 0 if absent.")
        train = [example(samples[:i]) for i in range(2, len(samples)+1, 2)]
        optimizer = dspy.GEPA(metric=metric, reflection_lm=lm, num_threads=1,
                              max_metric_calls=min(32, cfg.ai_max_iterations*3))
        improved = optimizer.compile(program, trainset=train[:-1], valset=train[-1:])
        return int(improved(cases=str(samples)).threshold)


if __name__ == "__main__":
    print(compile_rule(json.load(sys.stdin)))
