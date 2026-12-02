"""python -m simulation: run the simulated user experiments."""
import argparse
import os
import sys

from .experiments import EXPERIMENTS
from .personas import PERSONAS


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m simulation", description=__doc__)
    parser.add_argument("--only", nargs="+", choices=[e.story for e in EXPERIMENTS], help="experiment stories to run")
    parser.add_argument("--persona", choices=[p.slug for p in PERSONAS], help="run a single participant")
    parser.add_argument("--max-iter", type=int, default=25)
    parser.add_argument("--max-rpm", type=int)
    parser.add_argument("--dry-run", action="store_true", help="prepare every experiment without calling a model")
    args = parser.parse_args(argv)
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    experiments = [e for e in EXPERIMENTS if (e.story in args.only if args.only else not e.optional)]
    model = os.environ.get("SIMULATION_LLM", "")
    if not args.dry_run and not model:
        print("Set SIMULATION_LLM, for example anthropic/<model id>, and the provider's API key.", file=sys.stderr)
        return 2
    from .runner import run
    if args.dry_run:
        import tempfile

        from .experiments import instructions
        from .server import running_app
        from .personas import SKILLS
        try:
            from .crew import build_agent
        except ImportError:
            print("Install requirements-simulation.txt first.", file=sys.stderr)
            return 2
        from .browser import BrowserSession
        # CrewAI builds the provider client with the agent, so a placeholder key is enough here.
        os.environ.setdefault("OPENAI_API_KEY", "dry-run-placeholder")
        for experiment in experiments:
            with tempfile.TemporaryDirectory() as folder:
                with running_app(f"{folder}/app", experiment.seed_ideas, SKILLS) as base_url:
                    experiment.prepare(base_url)
                    for persona in experiment.participants:
                        instructions(experiment, persona)
                        build_agent(persona, "openai/gpt-4o-mini", BrowserSession(base_url))
            print(f"{experiment.story}: ready ({len(experiment.participants)} participants)")
        return 0
    from .crew import CrewRunner
    runner = CrewRunner(model, args.max_iter, args.max_rpm)
    directory, sessions = run(experiments, runner, model, args.persona)
    print(f"Reports: {directory}")
    return 0 if all(s["status"] == "complete" for s in sessions) else 1


if __name__ == "__main__":
    sys.exit(main())
