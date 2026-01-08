"""
API Testing MCP Server.

Provides HTTP request capabilities including:
- GET, POST, PUT, DELETE, PATCH requests
- Headers and authentication
- Response validation
- Test case generation
- Performance testing

Equivalent to curl/httpie/Postman.
"""

import asyncio
import json
import time
from enum import Enum
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx

from app.mcp.base import MCPServer, MCPServerFactory, MCPTool, MCPToolParameter, MCPToolResult, MCPToolType


class HTTPMethod(str, Enum):
    """HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class APITesterMCP:
    """
    API Testing MCP Server.

    Provides safe HTTP request capabilities with validation,
    timeout limits, and response assertion.
    """

    def __init__(self, default_timeout: int = 30):
        """
        Initialize API tester.

        Args:
            default_timeout: Default request timeout in seconds
        """
        self.default_timeout = default_timeout
        self.max_timeout = 120  # Maximum allowed timeout
        self.test_sessions: Dict[str, Dict] = {}

    def get_tools(self) -> List[MCPTool]:
        """Get available API testing tools."""
        return [
            MCPTool(
                name="http_request",
                description="Send HTTP request",
                input_schema={
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "Request URL"
                        },
                        "method": {
                            "type": "string",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
                            "description": "HTTP method",
                            "default": "GET"
                        },
                        "headers": {
                            "type": "object",
                            "description": "Request headers",
                            "additionalProperties": {"type": "string"}
                        },
                        "body": {
                            "description": "Request body (JSON object or string)"
                        },
                        "params": {
                            "type": "object",
                            "description": "URL query parameters",
                            "additionalProperties": {"type": "string"}
                        },
                        "auth": {
                            "type": "object",
                            "description": "Authentication",
                            "properties": {
                                "type": {
                                    "type": "string",
                                    "enum": ["basic", "bearer", "api_key"]
                                },
                                "username": {"type": "string"},
                                "password": {"type": "string"},
                                "token": {"type": "string"},
                                "api_key": {"type": "string"},
                                "api_key_header": {"type": "string"}
                            }
                        },
                        "timeout": {
                            "type": "integer",
                            "description": "Request timeout in seconds",
                            "default": 30,
                            "minimum": 1,
                            "maximum": 120
                        },
                        "follow_redirects": {
                            "type": "boolean",
                            "description": "Follow HTTP redirects",
                            "default": True
                        }
                    },
                    "required": ["url"]
                }
            ),
            MCPTool(
                name="api_validate_response",
                description="Validate API response against expectations",
                input_schema={
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "Request URL"
                        },
                        "method": {
                            "type": "string",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "default": "GET"
                        },
                        "expected_status": {
                            "type": "integer",
                            "description": "Expected HTTP status code"
                        },
                        "expected_headers": {
                            "type": "object",
                            "description": "Expected response headers"
                        },
                        "expected_body": {
                            "description": "Expected response body (partial match)"
                        },
                        "json_schema": {
                            "type": "object",
                            "description": "JSON schema to validate response against"
                        }
                    },
                    "required": ["url"]
                }
            ),
            MCPTool(
                name="api_performance_test",
                description="Test API endpoint performance",
                input_schema={
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "Request URL"
                        },
                        "method": {
                            "type": "string",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "default": "GET"
                        },
                        "iterations": {
                            "type": "integer",
                            "description": "Number of requests to send",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 100
                        },
                        "concurrent": {
                            "type": "integer",
                            "description": "Number of concurrent requests",
                            "default": 1,
                            "minimum": 1,
                            "maximum": 10
                        }
                    },
                    "required": ["url"]
                }
            ),
            MCPTool(
                name="api_generate_test",
                description="Generate test cases for API endpoint",
                input_schema={
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "API endpoint URL"
                        },
                        "method": {
                            "type": "string",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "default": "GET"
                        },
                        "test_types": {
                            "type": "array",
                            "description": "Types of tests to generate",
                            "items": {
                                "type": "string",
                                "enum": ["happy_path", "edge_cases", "error_cases", "security"]
                            },
                            "default": ["happy_path", "error_cases"]
                        }
                    },
                    "required": ["url"]
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        Execute an API testing tool.

        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            if tool_name == "http_request":
                return await self._http_request(arguments)
            elif tool_name == "api_validate_response":
                return await self._validate_response(arguments)
            elif tool_name == "api_performance_test":
                return await self._performance_test(arguments)
            elif tool_name == "api_generate_test":
                return await self._generate_test(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"API testing failed: {str(e)}"
            )

    async def _http_request(self, args: Dict[str, Any]) -> MCPToolResult:
        """Send HTTP request."""
        url = args["url"]

        # Validate URL
        if not self._validate_url(url):
            return MCPToolResult(
                success=False,
                output="",
                error="Invalid URL"
            )

        method = HTTPMethod(args.get("method", "GET"))
        headers = args.get("headers", {})
        body = args.get("body")
        params = args.get("params", {})
        timeout = min(args.get("timeout", self.default_timeout), self.max_timeout)
        follow_redirects = args.get("follow_redirects", True)

        # Handle authentication
        auth = args.get("auth")
        if auth:
            headers = self._add_auth_headers(headers, auth)

        try:
            start_time = time.time()

            async with httpx.AsyncClient(
                timeout=timeout,
                follow_redirects=follow_redirects
            ) as client:
                if method == HTTPMethod.GET:
                    response = await client.get(url, headers=headers, params=params)
                elif method == HTTPMethod.POST:
                    response = await client.post(
                        url,
                        headers=headers,
                        params=params,
                        json=body if isinstance(body, dict) else None,
                        content=body if isinstance(body, str) else None
                    )
                elif method == HTTPMethod.PUT:
                    response = await client.put(
                        url,
                        headers=headers,
                        params=params,
                        json=body if isinstance(body, dict) else None,
                        content=body if isinstance(body, str) else None
                    )
                elif method == HTTPMethod.DELETE:
                    response = await client.delete(url, headers=headers, params=params)
                elif method == HTTPMethod.PATCH:
                    response = await client.patch(
                        url,
                        headers=headers,
                        params=params,
                        json=body if isinstance(body, dict) else None,
                        content=body if isinstance(body, str) else None
                    )
                elif method == HTTPMethod.HEAD:
                    response = await client.head(url, headers=headers, params=params)
                elif method == HTTPMethod.OPTIONS:
                    response = await client.options(url, headers=headers, params=params)

            elapsed_time = time.time() - start_time

            # Parse response
            try:
                response_body = response.json()
                body_formatted = json.dumps(response_body, indent=2)
            except:
                response_body = response.text
                body_formatted = response_body

            result = {
                "status_code": response.status_code,
                "status_text": response.reason_phrase,
                "headers": dict(response.headers),
                "body": response_body,
                "elapsed_ms": round(elapsed_time * 1000, 2),
                "url": str(response.url)
            }

            output = f"""HTTP {method.value} {url}
Status: {response.status_code} {response.reason_phrase}
Time: {result['elapsed_ms']}ms

Headers:
{json.dumps(dict(response.headers), indent=2)}

Body:
{body_formatted}
"""

            return MCPToolResult(
                success=response.status_code < 400,
                output=output,
                metadata=result
            )

        except httpx.TimeoutException:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Request timed out after {timeout}s"
            )
        except httpx.RequestError as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Request failed: {str(e)}"
            )

    async def _validate_response(self, args: Dict[str, Any]) -> MCPToolResult:
        """Validate API response."""
        # First, make the request
        request_result = await self._http_request(args)

        if not request_result.success:
            return request_result

        # Extract response data
        response_data = request_result.metadata
        validations = []
        all_passed = True

        # Validate status code
        if "expected_status" in args:
            expected = args["expected_status"]
            actual = response_data["status_code"]
            passed = expected == actual
            all_passed = all_passed and passed
            validations.append({
                "check": "status_code",
                "expected": expected,
                "actual": actual,
                "passed": passed
            })

        # Validate headers
        if "expected_headers" in args:
            expected_headers = args["expected_headers"]
            actual_headers = response_data["headers"]

            for key, expected_value in expected_headers.items():
                actual_value = actual_headers.get(key)
                passed = actual_value == expected_value
                all_passed = all_passed and passed
                validations.append({
                    "check": f"header.{key}",
                    "expected": expected_value,
                    "actual": actual_value,
                    "passed": passed
                })

        # Validate body (partial match)
        if "expected_body" in args:
            expected_body = args["expected_body"]
            actual_body = response_data["body"]

            if isinstance(expected_body, dict) and isinstance(actual_body, dict):
                passed = self._dict_contains(actual_body, expected_body)
            else:
                passed = expected_body == actual_body

            all_passed = all_passed and passed
            validations.append({
                "check": "body",
                "expected": expected_body,
                "actual": actual_body,
                "passed": passed
            })

        # Format results
        output = "API Response Validation\n\n"
        for validation in validations:
            status = "✓" if validation["passed"] else "✗"
            output += f"{status} {validation['check']}\n"
            output += f"  Expected: {validation['expected']}\n"
            output += f"  Actual: {validation['actual']}\n\n"

        output += f"\nOverall: {'PASS' if all_passed else 'FAIL'}"

        return MCPToolResult(
            success=all_passed,
            output=output,
            metadata={
                "validations": validations,
                "passed": all_passed
            }
        )

    async def _performance_test(self, args: Dict[str, Any]) -> MCPToolResult:
        """Run performance test."""
        url = args["url"]
        method = args.get("method", "GET")
        iterations = args.get("iterations", 10)
        concurrent = args.get("concurrent", 1)

        # Run iterations
        results = []
        tasks = []

        async with httpx.AsyncClient(timeout=self.default_timeout) as client:
            for i in range(iterations):
                if len(tasks) >= concurrent:
                    # Wait for some to complete
                    done, tasks = await asyncio.wait(
                        tasks,
                        return_when=asyncio.FIRST_COMPLETED
                    )
                    for task in done:
                        result = await task
                        results.append(result)

                # Start new request
                task = asyncio.create_task(self._single_perf_request(client, url, method))
                tasks.add(task)

            # Wait for remaining
            if tasks:
                done = await asyncio.gather(*tasks)
                results.extend(done)

        # Calculate statistics
        response_times = [r["elapsed_ms"] for r in results if r.get("success")]
        status_codes = [r["status_code"] for r in results]

        if response_times:
            stats = {
                "total_requests": iterations,
                "successful": len([r for r in results if r.get("success")]),
                "failed": len([r for r in results if not r.get("success")]),
                "avg_response_time_ms": round(sum(response_times) / len(response_times), 2),
                "min_response_time_ms": round(min(response_times), 2),
                "max_response_time_ms": round(max(response_times), 2),
                "status_codes": dict((code, status_codes.count(code)) for code in set(status_codes))
            }

            output = f"""Performance Test Results
URL: {url}
Method: {method}
Iterations: {iterations}
Concurrent: {concurrent}

Results:
  Total Requests: {stats['total_requests']}
  Successful: {stats['successful']}
  Failed: {stats['failed']}

Response Times:
  Average: {stats['avg_response_time_ms']}ms
  Min: {stats['min_response_time_ms']}ms
  Max: {stats['max_response_time_ms']}ms

Status Codes:
{json.dumps(stats['status_codes'], indent=2)}
"""

            return MCPToolResult(
                success=True,
                output=output,
                metadata=stats
            )
        else:
            return MCPToolResult(
                success=False,
                output="",
                error="All requests failed"
            )

    async def _single_perf_request(
        self,
        client: httpx.AsyncClient,
        url: str,
        method: str
    ) -> Dict[str, Any]:
        """Execute single performance test request."""
        start = time.time()
        try:
            response = await client.request(method, url)
            elapsed = (time.time() - start) * 1000

            return {
                "success": True,
                "status_code": response.status_code,
                "elapsed_ms": elapsed
            }
        except Exception as e:
            elapsed = (time.time() - start) * 1000
            return {
                "success": False,
                "status_code": 0,
                "elapsed_ms": elapsed,
                "error": str(e)
            }

    async def _generate_test(self, args: Dict[str, Any]) -> MCPToolResult:
        """Generate test cases for API endpoint."""
        url = args["url"]
        method = args.get("method", "GET")
        test_types = args.get("test_types", ["happy_path", "error_cases"])

        test_cases = []

        if "happy_path" in test_types:
            test_cases.append({
                "name": "Happy Path - Valid Request",
                "method": method,
                "url": url,
                "expected_status": 200,
                "description": "Test successful request with valid parameters"
            })

        if "edge_cases" in test_types:
            test_cases.extend([
                {
                    "name": "Edge Case - Empty Body",
                    "method": method,
                    "url": url,
                    "body": {},
                    "description": "Test with empty request body"
                },
                {
                    "name": "Edge Case - Large Payload",
                    "method": method,
                    "url": url,
                    "description": "Test with large request payload"
                }
            ])

        if "error_cases" in test_types:
            test_cases.extend([
                {
                    "name": "Error Case - Invalid Method",
                    "method": "POST" if method == "GET" else "GET",
                    "url": url,
                    "expected_status": 405,
                    "description": "Test with wrong HTTP method"
                },
                {
                    "name": "Error Case - Not Found",
                    "method": method,
                    "url": url + "/nonexistent",
                    "expected_status": 404,
                    "description": "Test with non-existent resource"
                }
            ])

        if "security" in test_types:
            test_cases.extend([
                {
                    "name": "Security - SQL Injection",
                    "method": method,
                    "url": url,
                    "params": {"id": "1' OR '1'='1"},
                    "description": "Test SQL injection protection"
                },
                {
                    "name": "Security - XSS",
                    "method": method,
                    "url": url,
                    "body": {"input": "<script>alert('xss')</script>"},
                    "description": "Test XSS protection"
                }
            ])

        output = f"Generated {len(test_cases)} test cases for {method} {url}\n\n"
        output += json.dumps(test_cases, indent=2)

        return MCPToolResult(
            success=True,
            output=output,
            metadata={"test_cases": test_cases}
        )

    def _validate_url(self, url: str) -> bool:
        """Validate URL format and safety."""
        try:
            parsed = urlparse(url)

            # Must have scheme and netloc
            if not parsed.scheme or not parsed.netloc:
                return False

            # Only allow HTTP/HTTPS
            if parsed.scheme not in ["http", "https"]:
                return False

            # Block localhost in production (optional security measure)
            # if parsed.netloc.startswith("localhost"):
            #     return False

            return True
        except:
            return False

    def _add_auth_headers(self, headers: Dict[str, str], auth: Dict[str, Any]) -> Dict[str, str]:
        """Add authentication to headers."""
        headers = headers.copy()

        auth_type = auth.get("type", "bearer")

        if auth_type == "bearer":
            token = auth.get("token")
            if token:
                headers["Authorization"] = f"Bearer {token}"

        elif auth_type == "basic":
            import base64
            username = auth.get("username", "")
            password = auth.get("password", "")
            credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
            headers["Authorization"] = f"Basic {credentials}"

        elif auth_type == "api_key":
            api_key = auth.get("api_key")
            api_key_header = auth.get("api_key_header", "X-API-Key")
            if api_key:
                headers[api_key_header] = api_key

        return headers

    def _dict_contains(self, actual: dict, expected: dict) -> bool:
        """Check if actual dict contains all expected key-value pairs."""
        for key, value in expected.items():
            if key not in actual:
                return False
            if isinstance(value, dict) and isinstance(actual[key], dict):
                if not self._dict_contains(actual[key], value):
                    return False
            elif actual[key] != value:
                return False
        return True


def get_api_tester_mcp() -> APITesterMCP:
    """Get API Tester MCP instance."""
    return APITesterMCP()
