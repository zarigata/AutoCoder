"""
Chrome Analyzer MCP Server - Monitor and analyze Chrome browser state.

Provides tools to check if Chrome is running, gather browser details,
check health status, and analyze Chrome processes.
"""

import asyncio
import os
import platform
import subprocess
from typing import Dict, List, Optional

from app.mcp.base import (
    MCPServer,
    MCPServerFactory,
    MCPTool,
    MCPToolParameter,
    MCPToolType,
)


@MCPServerFactory.register("chrome_analyzer")
class ChromeAnalyzerServer(MCPServer):
    """
    MCP server for Chrome browser analysis.

    Provides tools to monitor Chrome browser state, processes,
    and health status for development and testing purposes.
    """

    def __init__(self):
        """Initialize Chrome Analyzer server."""
        super().__init__(
            name="chrome_analyzer",
            version="1.0.0",
            description="Monitor and analyze Chrome browser state",
            server_type=MCPToolType.BROWSER_CONTROL,
        )
        self.system = platform.system()

    async def _initialize(self):
        """Initialize Chrome analyzer resources."""
        # Detect Chrome installation
        self.chrome_path = self._detect_chrome_path()
        self.metadata["chrome_installed"] = self.chrome_path is not None
        self.metadata["system"] = self.system

        if self.chrome_path:
            print(f"🔍 Chrome detected at: {self.chrome_path}")
        else:
            print("⚠️  Chrome not detected on system")

    async def _shutdown(self):
        """Cleanup Chrome analyzer resources."""
        # Nothing to clean up
        pass

    async def _register_tools(self):
        """Register Chrome analyzer tools."""

        # Tool 1: Check if Chrome is running
        self.register_tool(
            MCPTool(
                name="is_chrome_running",
                description="Check if Chrome browser is currently running",
                tool_type=MCPToolType.BROWSER_CONTROL,
                parameters=[],
                handler=self._is_chrome_running,
            )
        )

        # Tool 2: Get Chrome process details
        self.register_tool(
            MCPTool(
                name="get_chrome_processes",
                description="Get details about running Chrome processes",
                tool_type=MCPToolType.BROWSER_CONTROL,
                parameters=[],
                handler=self._get_chrome_processes,
            )
        )

        # Tool 3: Get Chrome health status
        self.register_tool(
            MCPTool(
                name="get_chrome_health",
                description="Get comprehensive Chrome browser health status",
                tool_type=MCPToolType.BROWSER_CONTROL,
                parameters=[],
                handler=self._get_chrome_health,
            )
        )

        # Tool 4: Get Chrome installation info
        self.register_tool(
            MCPTool(
                name="get_chrome_info",
                description="Get Chrome installation and version information",
                tool_type=MCPToolType.BROWSER_CONTROL,
                parameters=[],
                handler=self._get_chrome_info,
            )
        )

        # Tool 5: Count Chrome windows
        self.register_tool(
            MCPTool(
                name="count_chrome_windows",
                description="Count the number of Chrome windows/tabs open",
                tool_type=MCPToolType.BROWSER_CONTROL,
                parameters=[],
                handler=self._count_chrome_windows,
            )
        )

    def _detect_chrome_path(self) -> Optional[str]:
        """
        Detect Chrome installation path.

        Returns:
            Chrome executable path if found, None otherwise
        """
        chrome_paths = {
            "Linux": [
                "/usr/bin/google-chrome",
                "/usr/bin/chromium",
                "/usr/bin/chromium-browser",
                "/snap/bin/chromium",
            ],
            "Darwin": [  # macOS
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ],
            "Windows": [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            ],
        }

        paths = chrome_paths.get(self.system, [])

        for path in paths:
            if os.path.exists(path):
                return path

        return None

    async def _is_chrome_running(self) -> Dict:
        """
        Check if Chrome is currently running.

        Returns:
            Dictionary with running status
        """
        try:
            processes = await self._get_chrome_process_list()
            running = len(processes) > 0

            return {
                "running": running,
                "process_count": len(processes),
                "system": self.system,
            }

        except Exception as e:
            return {
                "running": False,
                "error": str(e),
                "system": self.system,
            }

    async def _get_chrome_processes(self) -> Dict:
        """
        Get detailed information about Chrome processes.

        Returns:
            Dictionary with process details
        """
        try:
            processes = await self._get_chrome_process_list()

            process_details = []
            for proc in processes:
                process_details.append({
                    "pid": proc.get("pid"),
                    "name": proc.get("name"),
                    "memory_mb": proc.get("memory_mb"),
                    "cpu_percent": proc.get("cpu_percent"),
                })

            total_memory = sum(p.get("memory_mb", 0) for p in process_details)

            return {
                "process_count": len(process_details),
                "processes": process_details,
                "total_memory_mb": round(total_memory, 2),
                "system": self.system,
            }

        except Exception as e:
            return {
                "process_count": 0,
                "processes": [],
                "error": str(e),
                "system": self.system,
            }

    async def _get_chrome_health(self) -> Dict:
        """
        Get comprehensive Chrome health status.

        Returns:
            Dictionary with health information
        """
        try:
            # Check if running
            running_info = await self._is_chrome_running()

            # Get processes
            process_info = await self._get_chrome_processes()

            # Get installation info
            install_info = await self._get_chrome_info()

            # Determine health status
            healthy = (
                install_info.get("installed", False)
                and running_info.get("running", False)
                and process_info.get("process_count", 0) > 0
            )

            issues = []
            if not install_info.get("installed"):
                issues.append("Chrome not installed")
            if not running_info.get("running"):
                issues.append("Chrome not running")

            return {
                "healthy": healthy,
                "installed": install_info.get("installed", False),
                "running": running_info.get("running", False),
                "process_count": process_info.get("process_count", 0),
                "total_memory_mb": process_info.get("total_memory_mb", 0),
                "chrome_path": install_info.get("path"),
                "version": install_info.get("version"),
                "issues": issues,
                "system": self.system,
            }

        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "system": self.system,
            }

    async def _get_chrome_info(self) -> Dict:
        """
        Get Chrome installation and version information.

        Returns:
            Dictionary with installation info
        """
        try:
            installed = self.chrome_path is not None
            version = None

            if installed:
                # Try to get version
                try:
                    if self.system == "Linux":
                        result = subprocess.run(
                            [self.chrome_path, "--version"],
                            capture_output=True,
                            text=True,
                            timeout=5,
                        )
                        version = result.stdout.strip()
                    elif self.system == "Darwin":
                        result = subprocess.run(
                            [self.chrome_path, "--version"],
                            capture_output=True,
                            text=True,
                            timeout=5,
                        )
                        version = result.stdout.strip()
                except Exception:
                    version = "Unknown"

            return {
                "installed": installed,
                "path": self.chrome_path,
                "version": version,
                "system": self.system,
            }

        except Exception as e:
            return {
                "installed": False,
                "error": str(e),
                "system": self.system,
            }

    async def _count_chrome_windows(self) -> Dict:
        """
        Count Chrome windows/tabs.

        Returns:
            Dictionary with window count
        """
        try:
            processes = await self._get_chrome_process_list()

            # Count renderer processes as proxy for windows/tabs
            # Main process + renderer per window/tab
            renderer_count = sum(
                1 for p in processes if "renderer" in p.get("name", "").lower()
            )

            return {
                "window_estimate": max(1, renderer_count) if processes else 0,
                "total_processes": len(processes),
                "system": self.system,
            }

        except Exception as e:
            return {
                "window_estimate": 0,
                "error": str(e),
                "system": self.system,
            }

    async def _get_chrome_process_list(self) -> List[Dict]:
        """
        Get list of Chrome processes with details.

        Returns:
            List of process dictionaries
        """
        processes = []

        try:
            if self.system == "Linux":
                # Use ps command
                result = subprocess.run(
                    ["ps", "aux"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

                lines = result.stdout.split("\n")
                for line in lines:
                    if "chrome" in line.lower() or "chromium" in line.lower():
                        parts = line.split()
                        if len(parts) >= 11:
                            try:
                                processes.append({
                                    "pid": int(parts[1]),
                                    "cpu_percent": float(parts[2]),
                                    "memory_mb": float(parts[5]) / 1024,  # KB to MB
                                    "name": " ".join(parts[10:]),
                                })
                            except (ValueError, IndexError):
                                continue

            elif self.system == "Darwin":
                # macOS - use ps command
                result = subprocess.run(
                    ["ps", "aux"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

                lines = result.stdout.split("\n")
                for line in lines:
                    if "Chrome" in line or "Chromium" in line:
                        parts = line.split()
                        if len(parts) >= 11:
                            try:
                                processes.append({
                                    "pid": int(parts[1]),
                                    "cpu_percent": float(parts[2]),
                                    "memory_mb": float(parts[5]) / 1024,
                                    "name": " ".join(parts[10:]),
                                })
                            except (ValueError, IndexError):
                                continue

            elif self.system == "Windows":
                # Windows - use tasklist
                result = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq chrome.exe", "/FO", "CSV"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

                lines = result.stdout.split("\n")[1:]  # Skip header
                for line in lines:
                    if "chrome.exe" in line.lower():
                        parts = line.replace('"', "").split(",")
                        if len(parts) >= 2:
                            try:
                                processes.append({
                                    "pid": int(parts[1]),
                                    "name": parts[0],
                                    "memory_mb": 0,  # Not easily available
                                    "cpu_percent": 0,
                                })
                            except (ValueError, IndexError):
                                continue

        except subprocess.TimeoutExpired:
            print("⚠️  Timeout getting Chrome processes")
        except Exception as e:
            print(f"⚠️  Error getting Chrome processes: {e}")

        return processes


# Initialize server instance
chrome_analyzer = ChromeAnalyzerServer()
