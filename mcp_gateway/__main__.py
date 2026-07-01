"""Allow running mcp-gateway as a module: python -m gateway"""

from mcp_gateway.cli import main
import sys

sys.exit(main())
