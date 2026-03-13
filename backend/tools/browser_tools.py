import asyncio
import os
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright
from backend.tools.base import BaseTool, ToolResult, Finding


class BrowserTool(BaseTool):
    async def _save_artifact(
        self, session_id: str, tool_name: str, content: str
    ) -> str:
        workspace_root = os.path.abspath(
            os.path.join(os.getcwd(), "workspaces", session_id)
        )
        artifacts_dir = os.path.join(workspace_root, "artifacts")
        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        artifact_filename = f"{tool_name}_{timestamp}.txt"
        artifact_path = os.path.join(artifacts_dir, artifact_filename)

        with open(artifact_path, "w", encoding="utf-8") as f:
            f.write(content)

        return os.path.join("artifacts", artifact_filename)


class PageScraperTool(BrowserTool):
    @property
    def name(self) -> str:
        return "page_scraper"

    @property
    def description(self) -> str:
        return (
            "Scrapes full text content and structure from a URL. Args: url (required)"
        )

    async def run(self, session_id: str, url: str) -> ToolResult:
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context()
                page = await context.new_page()

                try:
                    await page.goto(url, wait_until="networkidle", timeout=30000)
                    content = await page.content()
                    text = await page.inner_text("body")

                    artifact_path = await self._save_artifact(
                        session_id, "page_scraper", content
                    )

                    return ToolResult(
                        success=True,
                        output=text,
                        artifact_path=artifact_path,
                        findings=[],
                    )
                except Exception as e:
                    return ToolResult(
                        success=False,
                        output=f"Failed to scrape {url}: {str(e)}",
                        artifact_path="",
                        findings=[],
                    )
                finally:
                    await browser.close()
        except Exception:
            return ToolResult(
                success=False,
                output="Browser tool not available in current environment.",
                artifact_path="",
                findings=[],
            )


class TechFingerprintTool(BrowserTool):
    @property
    def name(self) -> str:
        return "tech_fingerprint"

    @property
    def description(self) -> str:
        return "Detects web technologies, frameworks, and server-side components. Args: url (required)"

    async def run(self, session_id: str, url: str) -> ToolResult:
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                try:
                    await page.goto(url, wait_until="networkidle", timeout=30000)
                    content = await page.content()

                    findings = []
                    technologies = []

                    # Basic tech detection
                    tech_sigs = {
                        "Next.js": r"_next/static",
                        "React": r"react",
                        "Vue": r"vue",
                        "Angular": r"ng-content|ng-app",
                        "jQuery": r"jquery",
                        "Tailwind CSS": r"tailwindcss",
                        "Express": r"X-Powered-By: Express",
                    }

                    for tech, sig in tech_sigs.items():
                        if re.search(sig, content, re.IGNORECASE):
                            technologies.append(tech)
                            findings.append(
                                Finding(
                                    severity="low",
                                    type="technology_fingerprint",
                                    target=url,
                                    detail=f"Detected {tech}",
                                    evidence=tech,
                                ).to_dict()
                            )

                    output = (
                        f"Detected technologies: {', '.join(technologies)}"
                        if technologies
                        else "No specific technologies detected."
                    )
                    artifact_path = await self._save_artifact(
                        session_id, "tech_fingerprint", content
                    )

                    return ToolResult(
                        success=True,
                        output=output,
                        artifact_path=artifact_path,
                        findings=findings,
                    )
                except Exception as e:
                    return ToolResult(
                        success=False,
                        output=f"Error fingerpinting {url}: {str(e)}",
                        artifact_path="",
                        findings=[],
                    )
                finally:
                    await browser.close()
        except Exception:
            return ToolResult(
                success=False,
                output="Browser tool not available in current environment.",
                artifact_path="",
                findings=[],
            )


class FormFinderTool(BrowserTool):
    @property
    def name(self) -> str:
        return "form_finder"

    @property
    def description(self) -> str:
        return "Locates all HTML forms and input elements for testing. Args: url (required)"

    async def run(self, session_id: str, url: str) -> ToolResult:
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                try:
                    await page.goto(url, wait_until="networkidle", timeout=30000)

                    forms = await page.query_selector_all("form")
                    form_data = []

                    for i, form in enumerate(forms):
                        action = await form.get_attribute("action") or "#"
                        method = await form.get_attribute("method") or "GET"
                        inputs = await form.query_selector_all(
                            "input, textarea, select"
                        )
                        input_names = []
                        for inp in inputs:
                            name = (
                                await inp.get_attribute("name")
                                or await inp.get_attribute("id")
                                or "unnamed"
                            )
                            type_ = await inp.get_attribute("type") or "text"
                            input_names.append(f"{name} ({type_})")

                        form_info = f"Form {i+1}: {method.upper()} {action} | Inputs: {', '.join(input_names)}"
                        form_data.append(form_info)

                        # Log as finding for consideration
                        result_finding = Finding(
                            severity="low",
                            type="form_discovered",
                            target=url,
                            detail=f"Discovered {method.upper()} form at {action}",
                            evidence=form_info,
                        )

                    output = "\n".join(form_data) if form_data else "No forms found."
                    artifact_path = await self._save_artifact(
                        session_id, "form_finder", await page.content()
                    )

                    return ToolResult(
                        success=True,
                        output=output,
                        artifact_path=artifact_path,
                        findings=[
                            Finding(
                                severity="low",
                                type="form_discovered",
                                target=url,
                                detail=f"Total forms found: {len(form_data)}",
                                evidence=output,
                            ).to_dict()
                        ],
                    )
                except Exception as e:
                    return ToolResult(
                        success=False,
                        output=f"Error finding forms on {url}: {str(e)}",
                        artifact_path="",
                        findings=[],
                    )
                finally:
                    await browser.close()
        except Exception:
            return ToolResult(
                success=False,
                output="Browser tool not available in current environment.",
                artifact_path="",
                findings=[],
            )
