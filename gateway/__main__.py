"""Allow running mcp-gateway as a module: python -m gateway"""
from gateway.cli import main
import sys

sys.exit(main())
