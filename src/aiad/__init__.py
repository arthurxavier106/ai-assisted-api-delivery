"""Reference implementation for AI-assisted API delivery.

The package shows one pattern end to end: a ticket-driven migration agent that turns a
legacy gateway export into an OpenAPI contract, follows the team's written standards,
checks the governance contract and publishes to the target gateway only after a human
approves. Every external system is reached through tools that are also exposed over MCP.
"""

__version__ = "0.1.0"
