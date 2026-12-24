import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]


def main(argv):
    from scripts.ci.cases.quote_replay import main as run_quote

    def replay(provider, workspace):
        from scripts.ci.cases.redis_monthly_quote.scenario import replay as run_scenario

        return run_scenario(provider, workspace)

    return run_quote(argv, "redis-monthly-quote", replay)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
