from __future__ import annotations

import json
import re
from typing import Any, Dict

import vertexai
from vertexai.generative_models import FunctionDeclaration, GenerationConfig, GenerativeModel, Tool

from app.config import Settings


class VertexLLMService:
    def __init__(self, settings: Settings):
        if not settings.google_cloud_project:
            raise ValueError("GOOGLE_CLOUD_PROJECT is required for Vertex AI initialization")

        self._settings = settings
        vertexai.init(
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
        )

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_output_tokens: int = 1024,
    ) -> str:
        model = GenerativeModel(
            model_name=self._settings.vertex_model_name,
            system_instruction=system_prompt,
        )

        response = model.generate_content(
            user_prompt,
            generation_config=GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
        )

        return (response.text or "").strip()

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_output_tokens: int = 1024,
    ) -> Dict[str, Any]:
        raw = self.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        return self._safe_parse_json(raw)

    def call_single_function(
        self,
        *,
        user_prompt: str,
        function_name: str,
        function_description: str,
        parameters_schema: Dict[str, Any],
        system_prompt: str = "",
    ) -> Dict[str, Any]:
        if system_prompt:
            model = GenerativeModel(
                model_name=self._settings.vertex_model_name,
                system_instruction=system_prompt,
            )
        else:
            model = GenerativeModel(model_name=self._settings.vertex_model_name)

        declaration = FunctionDeclaration(
            name=function_name,
            description=function_description,
            parameters=parameters_schema,
        )
        tool = Tool(function_declarations=[declaration])

        response = model.generate_content(
            user_prompt,
            generation_config=GenerationConfig(temperature=0.0, max_output_tokens=256),
            tools=[tool],
        )

        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            if content is None:
                continue
            parts = getattr(content, "parts", None) or []
            for part in parts:
                function_call = getattr(part, "function_call", None)
                if function_call is None:
                    continue
                if getattr(function_call, "name", "") != function_name:
                    continue
                args = getattr(function_call, "args", {}) or {}
                return dict(args)

        return {}

    @staticmethod
    def _safe_parse_json(text: str) -> Dict[str, Any]:
        if not text:
            return {}

        stripped = text.strip()

        if stripped.startswith("```"):
            stripped = re.sub(r"^```(?:json)?", "", stripped).strip()
            stripped = re.sub(r"```$", "", stripped).strip()

        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return {}

        return {}
