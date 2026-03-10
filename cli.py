#!/usr/bin/env python3
"""京东CLI入口"""
import sys
from jd import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())
