"""API hooks with registration and auto-discovery."""

from __future__ import annotations

import copy
import importlib
import inspect
import pkgutil
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.cloud.aliyun.ros_validation.outcome import RosPreflightOutcome

if TYPE_CHECKING:
    from iac_code.tools.cloud.aliyun.api_contract import CanonicalWireContract

HookFn = Callable[..., ToolResult | RosPreflightOutcome | None]
ParameterNormalizer = Callable[..., None]
StepResultProjector = Callable[[dict[str, Any], Any], Any]

_hooks: dict[tuple[str, str], list[HookFn]] = {}
_parameter_normalizers: dict[tuple[str, str], list[ParameterNormalizer]] = {}
_action_aliases: dict[tuple[str, str], str] = {}
_step_result_projectors: dict[tuple[str, str], StepResultProjector] = {}
_model_content_hooks: dict[tuple[str, str], Callable[[str], str]] = {}
_loaded = False


def register_action_alias(product: str, alias: str, action: str) -> None:
    """Register an exact, product-scoped API action alias."""
    _action_aliases[(product.casefold(), alias.casefold())] = action


def normalize_action(product: str, action: str) -> str:
    """Resolve a registered alias before permissions, metadata and execution."""
    _ensure_loaded()
    return _action_aliases.get((product.casefold(), action.casefold()), action)


def before_call(product: str, action: str | list[str], *, prepend: bool = False):
    """Decorator to register a pre-call hook for (product, action).

    action can be a single string or a list of strings. Use prepend for policy
    checks that must run before request validation regardless of import order.
    """

    def decorator(fn: HookFn) -> HookFn:
        actions = action if isinstance(action, list) else [action]
        for a in actions:
            hooks = _hooks.setdefault((product, a), [])
            if prepend:
                hooks.insert(0, fn)
            else:
                hooks.append(fn)
        return fn

    return decorator


def parameter_normalizer(product: str, action: str | list[str]):
    """Register a pure parameter adapter, separate from blocking pre-call hooks."""

    def decorator(fn: ParameterNormalizer) -> ParameterNormalizer:
        actions = action if isinstance(action, list) else [action]
        for api_action in actions:
            _parameter_normalizers.setdefault((product.casefold(), api_action), []).append(fn)
        return fn

    return decorator


def model_content_hook(product: str, action: str):
    """Format the model's view of an API response in both normal chat and pipelines."""

    def decorator(fn: Callable[[str], str]):
        _model_content_hooks[(product.casefold(), action)] = fn
        return fn

    return decorator


def project_model_content(metadata: dict[str, Any], content: str) -> str:
    from iac_code.tools.cloud.aliyun.result_contract import aliyun_http_from_metadata

    http = aliyun_http_from_metadata(metadata)
    if not http or http.get("body_format") != "json" or http.get("content_state") != "inline_final":
        return content
    if not 200 <= http.get("status", 200) < 300:
        return content
    _ensure_loaded()
    hook = _model_content_hooks.get((http.get("product", "").casefold(), http.get("action", "")))
    return hook(content) if hook else content


def step_result_projector(product: str, action: str):
    """Register a pure projection of one API's model-facing Step result."""

    def decorator(fn: StepResultProjector) -> StepResultProjector:
        _step_result_projectors[(product.casefold(), action)] = fn
        return fn

    return decorator


def project_step_result(product: str, action: str, params: dict[str, Any], body: Any) -> Any:
    """Project a public Step result without mutating the request or raw response."""
    action = normalize_action(product, action)
    projector = _step_result_projectors.get((product.casefold(), action))
    return projector(params, body) if projector is not None else body


def normalize_parameters(
    product: str,
    action: str,
    params: dict[str, Any],
    *,
    contract: CanonicalWireContract | None = None,
) -> None:
    """Normalize copied params before binding/permission shapes and again before encoding.

    Adapters must be deterministic and idempotent, with no external operations.
    Structural normalization must not depend on metadata. Contract-dependent changes
    are limited to wire-equivalent scalar coercion before schema validation.
    """
    action = normalize_action(product, action)
    for normalizer in _parameter_normalizers.get((product.casefold(), action), []):
        if "contract" in inspect.signature(normalizer).parameters:
            normalizer(product, action, params, contract=contract)
        else:
            normalizer(product, action, params)


def normalize_invocation_input(tool_input: dict[str, Any]) -> dict[str, Any]:
    """Apply pure aliases before display and binding, without mutating the input.

    Keep rejected input intact for the normal permission preflight to report its
    validation error. A failed adapter must not escape into AgentLoop preparation
    or leave a partially normalized request eligible for approval.
    """
    from iac_code.tools.cloud.aliyun.api_contract import ApiContractError

    product, action = tool_input.get("product"), tool_input.get("action")
    if not isinstance(product, str) or not isinstance(action, str):
        return tool_input
    normalized_action = normalize_action(product, action)
    if normalized_action == action and not _parameter_normalizers.get((product.casefold(), normalized_action)):
        return tool_input
    normalized = copy.deepcopy(tool_input)
    try:
        normalized["action"] = normalized_action
        params = normalized.get("params")
        if isinstance(params, dict):
            normalize_parameters(product, normalized["action"], params)
    except ApiContractError:
        return tool_input
    return normalized


def run_hooks(
    product: str,
    action: str,
    params: dict[str, Any],
    *,
    context: ToolContext | None = None,
    read_only: bool = False,
) -> ToolResult | None:
    """Execute hooks and return the first blocking result.

    ``read_only`` gives the hook chain an isolated copy.  Stage-zero callers
    use it so no current or future hook can mutate the permission-bound input.
    """

    _ensure_loaded()
    hook_params = copy.deepcopy(params) if read_only else params
    for hook in _hooks.get((product, action), []):
        if "context" in inspect.signature(hook).parameters:
            result = hook(product, action, hook_params, context=context)
        else:
            result = hook(product, action, hook_params)
        if isinstance(result, RosPreflightOutcome):
            if context is not None:
                context.ros_preflight_outcome = result
            if result.blocking_result is not None:
                return result.blocking_result
            continue
        if result is not None:
            return result
    return None


def _ensure_loaded() -> None:
    """Auto-import all modules under hooks/ directory once."""
    global _loaded
    if _loaded:
        return
    _loaded = True
    hooks_dir = Path(__file__).parent / "hooks"
    if not hooks_dir.is_dir():
        return
    package = "iac_code.tools.cloud.aliyun.hooks"
    for info in pkgutil.iter_modules([str(hooks_dir)]):
        importlib.import_module(f"{package}.{info.name}")
