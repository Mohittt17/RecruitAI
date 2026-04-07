"""
run_backend.py
==============
Convenience startup script for the RecruitAI FastAPI backend.

Usage:
    python run_backend.py              # default: port 8000, dev mode
    python run_backend.py --port 9000
    python run_backend.py --prod       # production mode (no reload)
"""
import argparse
import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start RecruitAI backend")
    parser.add_argument("--host",  default="0.0.0.0",  help="Bind host (default 0.0.0.0)")
    parser.add_argument("--port",  type=int, default=8000, help="Port (default 8000)")
    parser.add_argument("--prod",  action="store_true",   help="Disable hot-reload (production)")
    args = parser.parse_args()

    print(f"""
╔══════════════════════════════════════════════╗
║         🤖  RecruitAI Backend               ║
║   AI Resume Intelligence Platform API       ║
╠══════════════════════════════════════════════╣
║  URL  : http://{args.host}:{args.port}
║  Docs : http://localhost:{args.port}/docs
║  Mode : {'Production' if args.prod else 'Development (hot-reload)'}
╚══════════════════════════════════════════════╝
""")

    uvicorn.run(
        "backend.main:app",
        host=args.host,
        port=args.port,
        reload=not args.prod,
        log_level="info",
    )
