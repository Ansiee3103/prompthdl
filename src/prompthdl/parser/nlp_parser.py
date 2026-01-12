import re

from ..core.models import (
    DesignComplexity,
    Port,
    PortDirection,
    RequirementSpec,
)
from ..utils.logger import get_logger

logger = get_logger(__name__)


class NLPParser:
    COMPLEXITY_KEYWORDS = {
        DesignComplexity.SIMPLE: [
            "counter",
            "mux",
            "multiplexer",
            "demux",
            "demultiplexer",
            "decoder",
            "encoder",
            "buffer",
            "register",
            "flip-flop",
            "latch",
            "gate",
            "simple",
            "basic",
        ],
        DesignComplexity.MODERATE: [
            "alu",
            "adder",
            "multiplier",
            "divider",
            "shift register",
            "fifo",
            "controller",
            "state machine",
            "fsm",
            "serial",
            "parallel",
            "moderate",
        ],
        DesignComplexity.COMPLEX: [
            "processor",
            "cpu",
            "uart",
            "spi",
            "i2c",
            "memory controller",
            "cache",
            "pipeline",
            "dma",
            "complex",
            "advanced",
        ],
    }

    @staticmethod
    def parse(prompt: str) -> RequirementSpec:
        logger.info("Parsing natural language requirement")

        module_name = NLPParser._extract_module_name(prompt)
        ports = NLPParser._extract_ports(prompt)
        functionality = NLPParser._extract_functionality(prompt)
        complexity = NLPParser._classify_complexity(prompt)
        additional_requirements = NLPParser._extract_additional_requirements(prompt)

        spec = RequirementSpec(
            prompt=prompt,
            module_name=module_name,
            ports=ports,
            functionality=functionality,
            complexity=complexity,
            additional_requirements=additional_requirements,
        )

        logger.info(
            f"Parsed requirement: module={module_name}, "
            f"complexity={complexity.value}, ports={len(ports)}"
        )
        return spec

    @staticmethod
    def _extract_module_name(prompt: str) -> str:
        from .validator import RequirementValidator

        prompt_lower = prompt.lower()
        
        # Avoid common action verbs that might be picked up as module names
        excluded_names = {"create", "design", "implement", "build", "make", "verilog", "code"}

        patterns = [
            r"module\s+(?:named?\s+)?['\"]?(\w+)['\"]?",
            r"(?:create|design|implement|build)\s+(?:a\s+)?(?:module\s+)?['\"]?(\w+)['\"]?",
            r"(?:called|named)\s+['\"]?(\w+)['\"]?",
        ]

        for pattern in patterns:
            match = re.search(pattern, prompt_lower)
            if match:
                name = match.group(1)
                if name not in excluded_names and RequirementValidator._validate_module_name(name):
                    logger.debug(f"Extracted module name from pattern: {name}")
                    return name
                else:
                    logger.warning(f"Extracted invalid or generic module name: {name}, continuing search")

        first_word_match = re.match(r"^(\w+)", prompt)
        if first_word_match:
            potential_name = first_word_match.group(1).lower()
            if potential_name not in excluded_names and RequirementValidator._validate_module_name(potential_name):
                logger.debug(f"Using first word as module name: {potential_name}")
                return potential_name
            else:
                logger.warning(f"First word is generic or invalid: {potential_name}")

        logger.warning("Could not extract valid module name, using default")
        return "design_module"

    @staticmethod
    def _extract_ports(prompt: str) -> list[Port]:
        ports = []

        port_patterns = [
            r"(\d+)[-\s]?bit\s+(input|output|inout)\s+(\w+)",
            r"(input|output|inout)\s+\[(\d+):0\]\s+(\w+)",
            r"(input|output|inout)\s+(\w+)",
        ]

        for pattern in port_patterns:
            matches = re.finditer(pattern, prompt, re.IGNORECASE)
            for match in matches:
                try:
                    if len(match.groups()) == 3 and match.group(1).isdigit():
                        width = int(match.group(1))
                        direction = PortDirection(match.group(2).lower())
                        name = match.group(3)
                    elif len(match.groups()) == 3 and match.group(2).isdigit():
                        direction = PortDirection(match.group(1).lower())
                        width = int(match.group(2)) + 1
                        name = match.group(3)
                    else:
                        direction = PortDirection(match.group(1).lower())
                        name = match.group(2)
                        width = 1

                    port = Port(
                        name=name,
                        direction=direction,
                        width=width,
                    )
                    ports.append(port)
                    logger.debug(f"Extracted port: {direction.value} {name}[{width}]")
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse port from match: {e}")
                    continue

        if not ports:
            logger.info("No explicit ports found, inferring common ports from context")
            prompt_lower = prompt.lower()

            if "clock" in prompt_lower or "clk" in prompt_lower:
                ports.append(Port(name="clk", direction=PortDirection.INPUT, width=1))
            if "reset" in prompt_lower or "rst" in prompt_lower:
                ports.append(Port(name="rst", direction=PortDirection.INPUT, width=1))

        return ports

    @staticmethod
    def _extract_functionality(prompt: str) -> str:
        sentences = re.split(r"[.!?]+", prompt)

        if sentences:
            return sentences[0].strip()

        return prompt.strip()

    @staticmethod
    def _classify_complexity(prompt: str) -> DesignComplexity:
        prompt_lower = prompt.lower()

        weights = {
            DesignComplexity.SIMPLE: 1,
            DesignComplexity.MODERATE: 2,
            DesignComplexity.COMPLEX: 3,
        }

        scores = {
            DesignComplexity.SIMPLE: 0,
            DesignComplexity.MODERATE: 0,
            DesignComplexity.COMPLEX: 0,
        }

        for complexity, keywords in NLPParser.COMPLEXITY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in prompt_lower:
                    scores[complexity] += weights[complexity]

        max_score = max(scores.values())
        if max_score == 0:
            logger.debug("No complexity keywords found, defaulting to SIMPLE")
            return DesignComplexity.SIMPLE

        priority_order = [
            DesignComplexity.COMPLEX,
            DesignComplexity.MODERATE,
            DesignComplexity.SIMPLE,
        ]

        for complexity in priority_order:
            if scores[complexity] == max_score:
                logger.debug(f"Classified complexity as: {complexity.value}")
                return complexity

        return DesignComplexity.SIMPLE

    @staticmethod
    def _extract_additional_requirements(prompt: str) -> list[str]:
        requirements = []

        requirement_patterns = [
            r"(?:must|should|need to|required to)\s+([^.!?]+)",
            r"(?:with|using|including)\s+([^.!?]+)",
        ]

        for pattern in requirement_patterns:
            matches = re.finditer(pattern, prompt, re.IGNORECASE)
            for match in matches:
                req = match.group(1).strip()
                if len(req) > 5:
                    requirements.append(req)
                    logger.debug(f"Extracted requirement: {req}")

        return requirements
