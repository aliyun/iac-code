"""Inspect the original selected plan's CMS -> OSS -> CDN implementation.

This is a template contract, not an upload test. Recognize applied WordPress
plugin or OSSFS configuration, without executing generated shell/PHP. Unknown
implementations need review; they are not nine independent business failures.
"""

from __future__ import annotations

import json
import posixpath
import re
import shlex
from fnmatch import fnmatchcase
from typing import Any

from scripts.ci.cases.cdn_oss_step2.checks import refs


def _text(value: Any, parameters: dict[str, Any]) -> str:
    """Resolve template strings symbolically; never run generated shell code."""
    if isinstance(value, dict):
        if "Ref" in value:
            name = value["Ref"]
            return str(parameters.get(name, "${" + name + "}"))
        if "Fn::GetAtt" in value:
            attribute = value["Fn::GetAtt"]
            name = ".".join(attribute) if isinstance(attribute, list) else attribute
            return str(parameters.get(name, "${" + name + "}"))
        if "Fn::Join" in value:
            separator, parts = value["Fn::Join"]
            return separator.join(_text(part, parameters) for part in parts)
        if "Fn::Replace" in value:
            replacements, original = value["Fn::Replace"]
            text = _text(original, parameters)
            for key, replacement in replacements.items():
                text = text.replace(key, _text(replacement, parameters))
            return text
        if "Fn::Sub" in value:
            substitution = value["Fn::Sub"]
            script, mapping = substitution if isinstance(substitution, list) else (substitution, {})
            replacements = {**parameters, **mapping}
            return re.sub(
                r"\$\{([^}]+)\}",
                lambda match: "${" + match[1][1:] + "}" if match[1].startswith("!") else (
                    _text(replacements[match[1]], parameters) if match[1] in replacements else match[0]
                ),
                script,
            )
        return ""
    return str(value) if value is not None else ""


def _expand(value: str, variables: dict[str, str]) -> str:
    return re.sub(
        r"\$\{([A-Za-z_][A-Za-z_0-9]*)\}|\$([A-Za-z_][A-Za-z_0-9]*)",
        lambda match: variables.get(match[1] or match[2], match[0]),
        value,
    )


def _shell(script: str) -> tuple[list[tuple[str, dict[str, str]]], dict[str, str]]:
    """Collect simple assignments and written heredocs, not a shell interpreter."""
    records, files, variables = [], {}, {}
    lines = iter(script.replace("\\\n", " ").splitlines())
    for line in lines:
        if line.lstrip().startswith("#"):
            continue
        literal = re.fullmatch(r'''\s*(\w+)=\$\(\s*cat\s+<<\s*(['"])(\w+)\2\s*''', line)
        if literal:
            body = []
            for part in lines:
                if part == literal[3]:
                    if next(lines, "").strip() == ")":
                        variables[literal[1]] = "\n".join(body)
                    break
                body.append(part)
            records.append((line, variables.copy()))
            continue
        heredoc = re.fullmatch(r"\s*cat\s*>\s*(\S+)\s*<<-?\s*['\"]?(\w+)['\"]?\s*", line)
        if heredoc:
            body = []
            for part in lines:
                if part.strip() == heredoc[2]:
                    files[_expand(heredoc[1], variables)] = "\n".join(body)
                    break
                body.append(part)
            records.append((line, variables.copy()))
            continue
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            continue
        formatted = re.fullmatch(r"\s*(\w+)=\$\((printf\s+.+)\)\s*", line)
        if formatted:
            previous = variables.copy()
            variables.pop(formatted[1], None)
            try:
                arguments = shlex.split(formatted[2])
                pattern = arguments[1]
                if not re.search(r"%(?!s|%)", pattern) and not any("$(" in word or "`" in word for word in arguments):
                    variables[formatted[1]] = pattern % tuple(_expand(word, previous) for word in arguments[2:])
            except (ValueError, TypeError, IndexError):
                pass  # Unknown command substitutions are never evaluated.
        if len(words) == 1 and re.match(r"^[A-Za-z_]\w*=", words[0]) and "$(" not in words[0]:
            name, value = words[0].split("=", 1)
            quoted = re.fullmatch(r"\s*[A-Za-z_]\w*='[^']*'\s*", line)
            variables[name] = value if quoted else _expand(value, variables)
        elif not formatted:
            assignment = re.match(r"\s*([A-Za-z_]\w*)=", line)
            conditional = re.match(r"\s*if\b[^;]*;\s*then\s+([A-Za-z_]\w*)=", line)
            if conditional or assignment:
                name = (conditional or assignment)[1]
                # Keep one opaque origin per runtime assignment. Reusing its
                # descendants is comparable; another assignment is a new origin.
                # No command substitution is executed or assumed to return a path.
                directory_find = re.fullmatch(
                    r'''\s*\w+=\$\(find(?:\s+/[\w./-]+)+\s+(?:-maxdepth\s+\d+\s+)?'''
                    r'''-type\s+f\s+-name\s+wp-config\.php\s+-printf\s+['"]%h\\n['"]'''
                    r'''(?:\s+2>/dev/null)?(?:\s*\|\s*head\s+-n\s+1)?(?:\s*\|\|\s*true)?\s*\)\s*''', line,
                )
                if conditional or directory_find or re.search(r"=\$\(dirname\s+", line):
                    variables[name] = f"__shell_{name}_{len(records)}__"
                else:
                    variables.pop(name, None)  # Never retain a stale literal.
        records.append((line, variables.copy()))
    return records, files


def _php_options(
    records: list[tuple[str, dict[str, str]]], files: dict[str, str],
) -> tuple[dict[str, str], str, bool]:
    """Follow an actual PHP invocation's environment into WordPress setters."""
    written = set()
    for line, variables in records:
        heredoc = re.match(r"\s*cat\s*>\s*(\S+)\s*<<", line)
        if heredoc:
            written.add(_expand(heredoc[1], variables))
        command = re.sub(r"^\s*(?:if\s+)?(?:\w+=\$\()?", "", line)
        call = re.match(r"((?:\w+=(?:\"[^\"]*\"|'[^']*'|[^\s\"']+)\s+)*)php\s+([^\s;)]+)", command)
        if not call:
            continue
        path = _expand(call[2].strip("\"'"), variables)
        body = files.get(path, "") if path in written else ""
        if not re.search(r"(?m)^\s*require(?:_once)?\b[^;]*wp-load\.php['\"]", body):
            continue
        environment = dict(word.split("=", 1) for word in shlex.split(call[1]))
        environment = {name: _expand(value, variables) for name, value in environment.items()}
        bindings = {
            match[1]: environment.get(match[2], "")
            for match in re.finditer(r"(?m)^\s*\$(\w+)\s*=\s*getenv\(['\"](\w+)['\"]\)\s*;", body)
        }
        options = {}
        for match in re.finditer(r"(?m)^\s*update_option\(['\"](\w+)['\"]\s*,\s*\$(\w+)\s*\)\s*;", body):
            if bindings.get(match[2]):
                options[match[1]] = bindings[match[2]]
        if options:
            return options, body, bool(re.match(r"^\s*if\s+", line))
    return {}, "", False


def _ossfs_config(script: str) -> dict[str, Any] | None:
    records, files = _shell(script)
    options, php, conditional = _php_options(records, files)
    options = {**_wp_options(script), **options}
    for bucket, mount, mount_options in _mount_commands(records):
        bucket, _, remote_prefix = bucket.partition(":/")
        root = str(options.get("_wp_root", ""))
        upload = str(options.get("upload_path", ""))
        configured_upload = upload
        if not upload and _path_origin(root):
            upload = posixpath.join(root, "wp-content/uploads")
        elif upload and not _path_origin(upload) and _path_origin(root):
            upload = posixpath.join(root, upload)
        if not _path_origin(upload) or _path_origin(upload) != _path_origin(mount):
            continue
        relative = posixpath.relpath(upload, mount)
        inside_mount = relative != ".." and not relative.startswith("../")
        prefix = "/".join(part for part in (remote_prefix.strip("/"), "" if relative == "." else relative) if part)
        options["upload_path"] = upload
        options["_upload_path_setting"] = configured_upload
        password = re.search(r"passwd_file=([^,\s]+)", mount_options)
        password_file = password[1] if password else "/etc/passwd-ossfs"
        credential_files: dict[str, list[str]] = {}
        for write, scope in records:
            # Follow private-file replacement as well as a direct write. A
            # temporary credential file is ineffective until moved into place.
            words = shlex.split(write, comments=True)
            if len(words) == 3 and words[0] == "mv":
                source, target = (_expand(word, scope) for word in words[1:])
                credential_files[target] = credential_files.pop(source, [])
            redirect = re.fullmatch(r"\s*((?:printf|echo)\s+.+?)\s*(>>?)\s*([^>\s]+)\s*", write)
            if redirect:
                target = _expand(redirect[3].strip("\"'"), scope)
                credentials = credential_files.setdefault(target, [])
                if redirect[2] == ">":
                    credentials.clear()
                fields = [_expand(word, scope) for word in shlex.split(redirect[1])]
                if len(fields) == 5 and fields[:2] == ["printf", "%s:%s:%s\\n"]:
                    credentials.append(":".join(fields[2:]))
                elif len(fields) == 4 and fields[:2] == ["printf", "%s:%s\\n"]:
                    credentials.append(bucket + ":" + ":".join(fields[2:]))
                elif len(fields) == 2 and fields[0] == "echo":
                    credentials.append(fields[1])
            else:
                overwrite = re.search(r"(?<!>)>>?\s*([^>\s]+)", write)
                if overwrite:
                    credential_files.pop(_expand(overwrite[1].strip("\"'"), scope), None)
        return {
            "bucket": bucket, "options": options, "object_prefix": prefix,
            "inside_mount": inside_mount, "credentials": credential_files.get(password_file, []), "php": php,
            "conditional": conditional, "password_file": password_file,
        }
    return None


def _path_origin(path: str) -> str:
    """Identify absolute paths or a tracked runtime root, without resolving it."""
    if path.startswith("/"):
        return "/"
    origin = posixpath.normpath(path).partition("/")[0]
    if not origin.startswith("__shell_") or not origin.endswith("__"):
        return ""
    name, separator, version = origin[len("__shell_"):-2].rpartition("_")
    return origin if separator and re.fullmatch(r"[A-Za-z_]\w*", name) and version.isdecimal() else ""


def _mount_commands(records):
    """Follow direct OSSFS calls or an applied six-field fstab row into mount."""
    rows = []
    for line, variables in records:
        for command in line.split("||"):
            written = re.fullmatch(r"\s*((?:printf|echo)\s+.*?)\s*>>\s*/etc/fstab\s*", command)
            if not written:
                continue
            words = [_expand(word, variables) for word in shlex.split(written[1])]
            value = words[-1] if (words[:2] == ["printf", "%s\\n"] and len(words) == 3
                                 or words[0] == "echo" and len(words) == 2) else ""
            fields = shlex.split(value)
            if len(fields) == 6 and fields[2] in {"fuse", "fuse.ossfs"}:
                if fields[2] == "fuse" and not fields[0].startswith("ossfs#"):
                    continue
                rows.append((fields[0].removeprefix("ossfs#"), fields[1], fields[3]))
        words = [_expand(word, variables) for word in shlex.split(line, comments=True)]
        if len(words) >= 3 and words[0] == "ossfs":
            yield words[1], words[2], ",".join(words[3:])
        elif len(words) >= 2 and words[0] == "mount":
            for row in rows:
                if row[1] in words[1:] or "-a" in words[1:]:
                    yield row


def _wp_wrappers(script: str) -> str:
    """Expand defined, single-command wp wrappers with exact argument forwarding."""
    script = _wp_command_variables(script)
    declarations = re.findall(r"(?m)^[ \t]*([A-Za-z_]\w*)\(\)[ \t]*\{", script)
    statements = dict(_shell(script)[0])
    wrappers = {}
    pattern = r"(?m)^[ \t]*([A-Za-z_]\w*)\(\)[ \t]*\{[ \t]*\n?[ \t]*([^\n]+?)[ \t]*\n?[ \t]*\}[ \t]*$"
    for match in re.finditer(pattern, script):
        if match[0].splitlines()[0] not in statements:
            continue  # A definition inside a quoted heredoc is data, not a shell function.
        body = match[2].strip().removesuffix(";").rstrip()
        if (declarations.count(match[1]) != 1 or not body.endswith('"$@"')
                or re.search(r"[;&|<>`]|\$\(", body)):
            continue
        try:
            words = shlex.split(body)
        except ValueError:
            continue
        if words[:1] == ["php"]:
            body = body[3:].lstrip()
            words = words[1:]
        if not words:
            continue
        program = words[0]
        variable = re.fullmatch(r"\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*))", program)
        if variable:
            name = variable[1] or variable[2]
            # Only a literal, stable executable assignment before the definition;
            # quoted shell data and arbitrary command substitutions do not count.
            assignments = re.findall(r"(?m)^[ \t]*(?:export[ \t]+)?" + re.escape(name) + r"=.*$", script)
            if (len(assignments) != 1 or re.search(r"\bunset[ \t]+" + re.escape(name) + r"\b", script)
                    or not re.match(r'^(?:"' + re.escape(program) + r'"|' + re.escape(program) + r')\s', body)):
                continue
            literal = re.fullmatch(r"\s*" + re.escape(name) + r"=['\"]?(/[\w/.-]+/wp|wp)['\"]?", assignments[0])
            program = statements[match[0].splitlines()[0]].get(name, "")
            if literal is None or program != literal[1]:
                continue
        if (program != "wp" and not (program.startswith("/") and posixpath.basename(program) == "wp")):
            continue
        if words[-1] != "$@" or not all(
            word in {"--allow-root", "--quiet", "--no-color"} or word.startswith("--path=")
            for word in words[1:-1]
        ):
            continue
        # Canonicalize only the executable; keep arguments and their quoting so
        # downstream option and failure checks see the actual forwarded command.
        executable = re.match(r'''^(?:"[^"]*"|'[^']*'|[^\s"']+)''', body)
        wrappers[match[1]] = (match.end(), "wp" + body[executable.end():-4].rstrip())

    def expand(match):
        definition = wrappers.get(match[2])
        return match[1] + definition[1] if definition and match.start() >= definition[0] else match[0]

    expanded = re.sub(r"(?m)^([ \t]*(?:if[ \t]+(?:![ \t]+)?)?)([A-Za-z_]\w*)(?=[ \t])", expand, script)
    statements = {line for line, _ in _shell(expanded)[0]}
    return "\n".join(
        re.sub(r"^([ \t]*(?:if[ \t]+(?:![ \t]+)?)?)/(?:[\w.-]+/)*wp(?=[ \t])", r"\1wp", line)
        if line in statements else line
        for line in expanded.split("\n")
    )


def _wp_command_variables(script: str) -> str:
    """Recognize known wp prefixes and quoted, single-executable variables."""
    rewrites: dict[str, set[str]] = {}
    for line, variables in _shell(script)[0]:
        call = re.match(r'''^([ \t]*(?:if[ \t]+(?:![ \t]+)?)?)(["']?)\$(?:\{(\w+)\}|(\w+))\2(?=[ \t])''', line)
        if not call or call[2] == "'":
            continue
        name = call[3] or call[4]
        if call[2] and (len(re.findall(r"(?m)^[ \t]*(?:export[ \t]+)?" + re.escape(name) + r"=", script)) != 1
                        or re.search(r"\bunset\s+" + re.escape(name) + r"\b", script)):
            continue  # Function bodies read executable variables at call time.
        prefix = variables.get(name, "")
        try:
            words = shlex.split(prefix)
        except ValueError:
            rewrites.setdefault(line, set()).add(line)
            continue
        executable = bool(words) and (words[0] == "wp" or (
            words[0].startswith("/") and posixpath.basename(words[0]) == "wp"
        ))
        if not executable or call[2] and len(words) != 1 or not all(
            word in {"--allow-root", "--quiet", "--no-color"} or word.startswith("--path=") and "$" not in word
            for word in words[1:]
        ):
            rewrites.setdefault(line, set()).add(line)
            continue
        replacement = call[1] + shlex.join(["wp", *words[1:]]) + line[call.end():]
        rewrites.setdefault(line, set()).add(replacement)
    # Repeated text with different scopes is ambiguous; do not choose one.
    return "\n".join(
        next(iter(rewrites[line])) if len(rewrites.get(line, ())) == 1 else line
        for line in script.split("\n")
    )


def _config_flags(words: list[str]) -> dict[str, str]:
    flags = {}
    tail = iter(words)
    for word in tail:
        if not word.startswith("--"):
            continue
        name, separator, value = word[2:].partition("=")
        if name in {"anchor", "placement", "type"}:
            flags[name] = value if separator else next(tail, "")
    return flags


def _wp_options(script: str) -> dict[str, Any]:
    """Read literal JSON assignments consumed by actual wp option update commands."""
    options = {}
    cwd = ""
    for line, assignments in _shell(script)[0]:
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            continue
        if not words:
            continue
        # Shell splits an unquoted argument variable, but preserves a quoted
        # variable as one word. shlex alone loses this distinction.
        argument_variables = set(re.findall(r'''(?<![\w"'])\$(\w+)(?=\s|$)''', line))
        expanded = []
        for position, word in enumerate(words):
            if position and word.startswith("$") and word[1:] in argument_variables:
                expanded.extend(_expand(word, assignments).split())
            else:
                expanded.append(_expand(word, assignments))
        words = expanded
        if words[0] == "cd" and len(words) == 2:
            cwd = words[1]
        if words[0] == "su" and "-c" in words:
            index = words.index("-c") + 1
            words = shlex.split(words[index]) if index < len(words) else []
        if not words:
            continue
        # Do not count echo, comments, descriptions, or an unused JSON blob.
        if words[0] != "wp":
            continue
        index = next((i for i, word in enumerate(words) if word in {"option", "config"}), len(words))
        if words[index : index + 2] not in (["option", "update"], ["config", "set"]) or len(words) < index + 4:
            continue
        name = words[index + 2]
        values = []
        tail = iter(words[index + 3:])
        for word in tail:
            if word == "--format":
                next(tail, None)
            elif not word.startswith("--"):
                values.append(word)
        if not values:
            continue
        value = values[0]
        root = next((word.partition("=")[2] for word in words if word.startswith("--path=")), cwd)
        if root:
            options["_wp_root"] = root
        value = _expand(value, assignments)
        if words[index] == "config":
            flags = _config_flags(words)
            if (flags.get("type", "constant") == "constant"
                    and name in {"WP_HOME", "WP_SITEURL", "WP_CONTENT_URL", "WP_CONTENT_DIR", "UPLOADS"}):
                options["_constant_" + name] = value
                if name == "WP_SITEURL":
                    anchor = flags.get("anchor")
                    placement = flags.get("placement", "before")
                    # The default anchor is the stop-editing comment, before
                    # bootstrap on either side. EOF is after bootstrap. Only
                    # recognize an explicit loader anchor with known semantics.
                    before = None
                    if anchor is None and placement in {"before", "after"}:
                        before = True
                    elif anchor == "EOF":
                        before = False
                    elif (anchor and placement in {"before", "after"} and re.fullmatch(
                        r'''require(?:_once)?\s+ABSPATH\s*\.\s*['"]wp-settings\.php['"]\s*;''', anchor,
                    )):
                        before = placement == "before"
                    options["_siteurl_before_bootstrap"] = before
            continue
        try:
            options[name] = json.loads(value) if name == "oss_options" else value
        except json.JSONDecodeError:
            continue
    return options


def _media_url(options: dict[str, Any], script: str) -> str:
    """Accept explicit core URLs or WordPress's known standard-layout default."""
    if any("_constant_" + name in options for name in ("WP_CONTENT_URL", "WP_CONTENT_DIR", "UPLOADS")) or re.search(
        r'''\bdefine\s*\(\s*['"](?:WP_CONTENT_URL|WP_CONTENT_DIR|UPLOADS|WP_SITEURL)['"]''', script,
    ):
        return ""
    explicit = str(options.get("upload_url_path", "")).rstrip("/")
    if explicit:
        return explicit
    siteurl = str(options.get("siteurl", "")).rstrip("/")
    constant = options.get("_constant_WP_SITEURL")
    if constant is not None:
        before = options.get("_siteurl_before_bootstrap", True)
        if before is True:
            siteurl = str(constant).rstrip("/")
        elif before is None and str(constant).rstrip("/") != siteurl:
            return ""  # An unknown insertion point cannot prove the effective URL.
    # Custom constants/layouts require explicit evidence instead of guessing
    # their effective URL. Plugin JSON is not the core option's runtime source.
    if (options.get("_upload_path_setting", options.get("upload_path")) in {"", "wp-content/uploads"}
            and re.match(r"^https?://[^/\s]+(?:/[^\s]*)?$", siteurl)):
        return siteurl + "/wp-content/uploads"
    return ""


def _dependencies(name: str, resources: dict[str, Any]) -> set[str]:
    pending, found = [name], set()
    while pending:
        current = pending.pop()
        if current in found or current not in resources:
            continue
        found.add(current)
        resource = resources[current]
        explicit = resource.get("DependsOn", [])
        explicit = [explicit] if isinstance(explicit, str) else explicit
        pending.extend((refs(resource.get("Properties", {})) | set(explicit)) - found)
    return found


def _upload_policies(
    resources: dict[str, Any], user: str, bucket: str, parameters: dict[str, Any], required: set[str],
    object_prefix: str = "",
) -> tuple[set[str], set[str]]:
    matches, granted = set(), set()
    for name, resource in resources.items():
        props = resource.get("Properties", {})
        if name == user:
            documents = [policy.get("PolicyDocument", {}) for policy in props.get("Policies", [])]
        elif resource.get("Type") == "ALIYUN::RAM::ManagedPolicy" and user in refs(props.get("Users", [])):
            documents = [props.get("PolicyDocument", {})]
        else:
            continue
        for document in documents:
            for statement in document.get("Statement", []):
                actions = statement.get("Action", [])
                actions = [actions] if isinstance(actions, str) else actions
                targets = statement.get("Resource", [])
                targets = [targets] if isinstance(targets, (str, dict)) else targets
                scoped = [_text(target, parameters) for target in targets]
                owner = str(parameters.get("ALIYUN::AccountId", "${ALIYUN::AccountId}"))
                bucket_arns = ["acs:oss:*:" + account + ":" + bucket for account in ("*", owner)]
                if statement.get("Effect") != "Allow" or not scoped or not all(
                    any(target == arn or target.startswith(arn + "/") for arn in bucket_arns) for target in scoped
                ):
                    continue
                for action in required:
                    bucket_action = action in {"oss:ListObjects", "oss:ListMultipartUploads"}
                    object_key = "/".join(part for part in (object_prefix.strip("/"), "ci-file.jpg") if part)
                    if any(fnmatchcase(action, pattern) for pattern in actions) and any(
                        fnmatchcase(arn if bucket_action else arn + "/" + object_key, scope)
                        for arn in bucket_arns for scope in scoped
                    ):
                        matches.add(name)
                        granted.add(action)
    missing = required - granted
    return (set() if missing else matches), missing


def _media_route(
    resources: dict[str, Any], bucket: str, domain: str, prefix: str, parameters: dict[str, Any], url_prefix: str,
) -> bool:
    functions = {}
    for name, item in resources.items():
        props = item.get("Properties", {})
        if item.get("Type") == "ALIYUN::CDN::DomainConfig" and _text(props.get("DomainNames"), parameters) == domain:
            functions[name] = props.get("FunctionList", [])
    paths = [
        "/" + "/".join(part for part in (url_prefix, filename) if part)
        for filename in ("ci-file.jpg", "2026/12/ci-file.jpg")
    ]
    for items in functions.values():
        for function in items:
            args = {arg.get("ArgName"): arg.get("ArgValue") for arg in function.get("FunctionArgs", [])}
            if function.get("FunctionName") != "origin_dns_host" or bucket not in refs(args.get("ali_origin_dns_host")):
                continue
            rule_ids = set().union(*(_dependencies(name, resources) for name in refs(function.get("ParentId"))))
            for rule_id in rule_ids:
                for condition in functions.get(rule_id, []):
                    if condition.get("FunctionName") != "condition":
                        continue
                    raw = next(
                        (
                            arg.get("ArgValue")
                            for arg in condition.get("FunctionArgs", [])
                            if arg.get("ArgName") == "rule"
                        ),
                        "",
                    )
                    try:
                        rule = json.loads(_text(raw, parameters))
                    except json.JSONDecodeError:
                        continue
                    match = rule.get("match", {})
                    criteria = match.get("criteria", [])
                    if rule.get("status") != "enable" or not criteria:
                        continue
                    results = []
                    for path in paths:
                        tests = []
                        for criterion in criteria:
                            operator = criterion.get("matchOperator")
                            values = criterion.get("matchValue", [])
                            if (
                                criterion.get("matchType") != "uri"
                                or operator not in {"contains", "prefix"}
                                or not isinstance(values, list)
                                or not values
                            ):
                                break  # Unknown conditions require review, even when negated.
                            hit = any(
                                value in path if operator == "contains" else path.startswith(value) for value in values
                            )
                            tests.append(not hit if criterion.get("negate") else hit)
                        results.append(
                            len(tests) == len(criteria) and (any(tests) if match.get("logic") == "or" else all(tests))
                        )
                    rewrites = [f for group in functions.values() for f in group
                                if f.get("FunctionName") == "back_to_origin_url_rewrite"
                                and (not f.get("ParentId") or rule_id in refs(f.get("ParentId")))]
                    mapping = prefix == url_prefix
                    if rewrites:
                        rewrite = rewrites[0]
                        args = {a.get("ArgName"): _text(a.get("ArgValue"), parameters)
                                for a in rewrite.get("FunctionArgs", [])}
                        target = "/" + (prefix + "/" if prefix else "") + "$1"
                        mapping = (
                            len(rewrites) == 1 and args.get("source_url") in {
                                "^/" + url_prefix + "/(.*)$", "^/" + re.escape(url_prefix) + "/(.*)$",
                            } and args.get("target_url") == target and args.get("flag") in {"break", "enhance_break"}
                        )
                    if all(results) and mapping:
                        return True
    return False


def application_checks(
    template: dict[str, Any], *, parameters: dict[str, Any], diagnostics: dict[str, Any] | None = None,
) -> dict[str, bool]:
    defaults = {
        name: spec["Default"]
        for name, spec in template.get("Parameters", {}).items()
        if isinstance(spec, dict) and "Default" in spec
    }
    values = {**defaults, **parameters}
    diagnostics = diagnostics if diagnostics is not None else {}
    diagnostics.update({"status": "unverified", "implementation": "unrecognized", "missing_actions": []})
    resources = {name: item for name, item in template.get("Resources", {}).items() if isinstance(item, dict)}
    apps = {name for name, item in resources.items() if item.get("Type") == "ALIYUN::SWAS::Instance"}
    buckets = {name: item for name, item in resources.items() if item.get("Type") == "ALIYUN::OSS::Bucket"}
    domains = [item for item in resources.values() if item.get("Type") == "ALIYUN::CDN::Domain"]
    checks = dict.fromkeys(
        [
            "CMS upload adapter is configured on the selected application",
            "CMS uploads target the selected OSS bucket",
            "CMS upload identity has a scoped OSS write grant",
            "CMS initialization waits for storage and upload authorization",
            "CMS media URL prefix maps to the selected CDN and upload directory",
            "CDN routes the CMS media directory to the same OSS bucket",
            "CMS media offload preserves the selected local storage policy",
            "CMS initialization reports critical failures",
            "CMS initialization does not log storage credentials",
        ],
        False,
    )
    unknown = {next(iter(checks)): False}
    if len(apps) != 1 or len(buckets) != 1 or len(domains) != 1:
        return unknown
    bucket_id, bucket_resource = next(iter(buckets.items()))
    bucket = _text(bucket_resource.get("Properties", {}).get("BucketName", {"Ref": bucket_id}), values)
    # A Bucket Ref / Name attribute and its explicit BucketName denote the same
    # bucket. Resolve these aliases for both command and policy comparisons.
    values.update({bucket_id: bucket, bucket_id + ".Name": bucket})
    users = {name: item for name, item in resources.items() if item.get("Type") == "ALIYUN::RAM::User"}
    for user, item in users.items():
        values[user] = _text(item.get("Properties", {}).get("UserName", {"Ref": user}), values)
        values[user + ".UserName"] = values[user]
    domain = _text(domains[0].get("Properties", {}).get("DomainName"), values)
    for name, resource in resources.items():
        props = resource.get("Properties", {})
        if resource.get("Type") != "ALIYUN::SWAS::RunCommand" or not (refs(props.get("InstanceId")) & apps):
            continue
        script = _text(props.get("CommandContent"), values)
        if props.get("EnableParameter") is True:
            provided = props.get("Parameters", {})
            bindings = ({key: _text(value, values) for key, value in provided.items()}
                        if isinstance(provided, dict) else {})
            script = re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: bindings.get(m[1], m[0]), script)
        script = _wp_wrappers(script)
        options = _wp_options(script)
        config = options.get("oss_options")
        activated = re.search(
            r"(?m)^\s*(?:if\s+!\s+)?wp\s+[^\n]*\bplugin\s+"
            r"(?:activate\s+oss-aliyun\b|install\s+oss-aliyun\b[^\n]*--activate\b)",
            script,
        )
        mount = _ossfs_config(script)
        plugin = isinstance(config, dict) and bool(activated)
        if not plugin and mount is None:
            continue
        diagnostics["implementation"] = "oss-aliyun+wp-cli" if plugin else "ossfs+wordpress"
        # Every result must describe this same initialization, not a union of
        # unrelated partial commands that individually satisfy different checks.
        checks["CMS upload adapter is configured on the selected application"] = True
        if mount is not None and not plugin:
            options = mount["options"]
            config = {"bucket": mount["bucket"], "upload_url_path": options.get("upload_url_path", "")}
        checks["CMS uploads target the selected OSS bucket"] = config.get("bucket") == bucket
        upload_path = str(options.get("upload_path", "")).strip("/")
        object_prefix = ("" if upload_path == "." else upload_path) if plugin else mount["object_prefix"]
        required = {"oss:PutObject"}
        if not plugin:
            # OSSFS 1.x documented minimum, including bucket-level listing.
            required |= {"oss:GetObject", "oss:ListObjects", "oss:DeleteObject", "oss:AbortMultipartUpload",
                         "oss:ListMultipartUploads"}
        policies = set()
        missing_actions = required.copy()
        for key, item in resources.items():
            if item.get("Type") != "ALIYUN::RAM::AccessKey":
                continue
            key_id, key_secret = "${" + key + ".AccessKeyId}", "${" + key + ".AccessKeySecret}"
            bound = (
                config.get("accessKeyId") == key_id and config.get("accessKeySecret") == key_secret
                if plugin else any(value in mount["credentials"] for value in (
                    bucket + ":" + key_id + ":" + key_secret, key_id + ":" + key_secret,
                ))
            )
            if not bound:
                continue
            for user in users:
                if user in _dependencies(key, resources) and (
                    _text(item.get("Properties", {}).get("UserName"), values) == values[user]
                ):
                    matched, missing = _upload_policies(resources, user, bucket, values, required, object_prefix)
                    policies |= matched
                    missing_actions &= missing
        diagnostics["missing_actions"] = sorted(missing_actions)
        checks["CMS upload identity has a scoped OSS write grant"] = bool(policies)
        dependencies = _dependencies(name, resources)
        checks["CMS initialization waits for storage and upload authorization"] = (
            bucket_id in dependencies and bool(policies & dependencies) and props.get("Sync") is True
        )
        url = _media_url(options, script)
        url_prefix = None
        for base in ("https://" + domain, "http://" + domain):
            if url == base or url.startswith(base + "/"):
                url_prefix = url[len(base):].strip("/")
        mapped = url_prefix is not None and bool(upload_path) and _media_route(
            resources, bucket_id, domain, object_prefix, values, url_prefix,
        )
        checks["CMS media URL prefix maps to the selected CDN and upload directory"] = (
            bool(domain and upload_path)
            and (plugin or mount["inside_mount"])
            and mapped
        )
        checks["CDN routes the CMS media directory to the same OSS bucket"] = mapped
        # This adapter compares esc_attr(option) with the string 'true'; a JSON
        # boolean is not interchangeable. Its core upload options are separate
        # from oss_options, just as in the plugin's settings save operation.
        checks["CMS media offload preserves the selected local storage policy"] = (
            config.get("nolocalsaving") == "true" if plugin else mount["inside_mount"]
        )
        errexit = bool(
            re.search(r"(?m)^\s*set\s+-[a-z]*e[a-z]*(?:\s|$)", script)
        )
        aborters = re.findall(r"(?m)^\s*(\w+)\(\)\s*\{[^\n]*\bexit\s+[1-9][^\n]*\}", script)
        write_action = r"\b(?:option\s+update|plugin\s+(?:install|activate)|config\s+set|core\s+install)\b"
        writes = [line for line, _ in _shell(script)[0]
                  if re.match(r"^\s*wp\s+", line) and re.search(write_action, line)]
        guarded = bool(aborters and writes) and all(
            re.search(r"\|\|\s*(?:" + "|".join(map(re.escape, aborters)) + r")\b", line) for line in writes
        )
        checks["CMS initialization reports critical failures"] = (errexit or guarded) and not re.search(
            r'(?m)(?:^\s*|[";(]\s*)(?:wp|ossfs|php|mount)\s+[^\n]*\|\|\s*(?:true|:)(?:\s|$)', script,
        ) and not re.search(
            r'''(?m)^\s*(?:\w+=(?:"[^"]*"|'[^']*'|[^\s"']+)\s+)+(?:wp|ossfs|php|mount)\s+'''
            r"[^\n]*\|\|\s*(?:true|:)(?:\s|$)", script,
        )
        # A missing candidate root makes find fail, even when another root
        # contains WordPress. Under errexit + pipefail this assignment exits
        # before the retry/check below it. Refer uncertain forms to the Agent
        # instead of granting a static pass after recognizing WP-CLI arguments.
        if errexit and re.search(r"\bpipefail\b", script):
            for line in script.splitlines():
                if (re.search(r'^\s*\w+="?\$\(\s*find\s+(?:/[^\s|;]+\s+){2,}', line)
                        and re.search(r"\|\s*head\b", line) and "||" not in line):
                    checks["CMS initialization reports critical failures"] = False
        for optional in re.finditer(r"(?ms)if\s+command\s+-v\s+wp\b[^\n]*?then(.*?)^\s*fi\b", script):
            if "option update" in optional[1] and "else" not in optional[1]:
                checks["CMS initialization reports critical failures"] = False
        if not plugin and mount["php"]:
            php = mount["php"]
            checks["CMS initialization reports critical failures"] &= bool(
                all("get_option('" + option + "')" in php or 'get_option("' + option + '")' in php
                    for option in ("upload_path", "upload_url_path"))
                and re.search(r"exit\([^;]*\?\s*0\s*:\s*1\s*\)", php)
                and (not mount["conditional"] or re.search(
                    r'if\s*\[\s*"\$\w+"\s*!=\s*"1"\s*\];\s*then[^\n]*\bexit\s+[1-9]', script,
                ))
            )
        checks["CMS initialization does not log storage credentials"] = not (
            any(
                re.search(r"\bwp\b[^\n]*\boption\s+(?:get\s+oss_options\b|"
                          r"pluck\s+oss_options\s+(?:accessKeyId|accessKeySecret)\b)", line)
                and not re.search(r"\boption\s+(?:get|pluck)\s+oss_options\b[^|]*\|\s*grep\s+-q(?:\s|$)", line)
                for line in script.splitlines()
            )
            or re.search(r"(?m)^\s*set\s+-[a-z]*x", script)
        )
        # Writing a private credential file is not logging it. Follow simple
        # variable aliases so echo "$SECRET" does not evade the check.
        for line, variables in _shell(script)[0]:
            redirect = re.search(r"(?<![>&])>\s*([^\s&]+)", line)
            private_file = redirect and not redirect[1].strip("\"'").startswith("/dev/")
            if re.match(r"^\s*(?:cat|echo|printf)\s+", line) and not private_file:
                expanded = _expand(line, variables)
                if "AccessKeySecret}" in expanded or (not plugin and mount["password_file"] in expanded):
                    checks["CMS initialization does not log storage credentials"] = False
        diagnostics["status"] = "verified" if all(checks.values()) else "failed"
        diagnostics["failed_checks"] = [name for name, passed in checks.items() if not passed]
        return checks
    diagnostics["reason"] = "No statically recognized applied upload configuration; inspect the retained template."
    return unknown
